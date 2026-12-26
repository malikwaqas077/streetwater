import { Minus, Plus, RotateCcw } from 'lucide-react'
import { useEffect, useRef, useState, type ReactNode } from 'react'
import type { Route } from '../api/client'

type Box = { x: number; y: number; w: number }
export type Pin = { name: string; x: number; y: number; tone?: 'place' | 'seen' }

/** The map: ground, water, routes and pins in metres. Drag, wheel, pinch, arrow keys and buttons move it. */
export function FloodMap({ width, height, water, routes = [], pins = [], onPick, focus, label, children }: {
  width: number; height: number; water?: string; routes?: Route[]; pins?: Pin[]; onPick?: (x: number, y: number) => void; focus?: string; label: string; children?: ReactNode
}) {
  const [box, setBox] = useState<Box>({ x: 0, y: 0, w: width })
  const svg = useRef<SVGSVGElement>(null)
  const fingers = useRef(new Map<number, { x: number; y: number }>())
  const moved = useRef(0)
  const [px, setPx] = useState(700)
  useEffect(() => { const o = new ResizeObserver(([e]) => setPx(e.contentRect.width || 700)); o.observe(svg.current!); return () => o.disconnect() }, [])
  const hold = (b: Box): Box => {
    const w = Math.min(width, Math.max(260, b.w)), h = (w * height) / width
    return { w, x: Math.min(width - w, Math.max(0, b.x)), y: Math.min(height - h, Math.max(0, b.y)) }
  }
  const zoom = (by: number, at?: { x: number; y: number }) => setBox((b) => {
    const h = (b.w * height) / width, p = at ?? { x: b.x + b.w / 2, y: b.y + h / 2 }
    const w = Math.min(width, Math.max(260, b.w * by)), k = w / b.w
    return hold({ w, x: p.x - (p.x - b.x) * k, y: p.y - (p.y - b.y) * k })
  })
  const place = (e: { clientX: number; clientY: number }) => {
    const r = svg.current!.getBoundingClientRect()
    return { x: box.x + ((e.clientX - r.left) / r.width) * box.w, y: box.y + ((e.clientY - r.top) / r.width) * box.w }
  }
  useEffect(() => {
    const el = svg.current!
    const wheel = (e: WheelEvent) => {
      if (!e.ctrlKey && !e.metaKey && document.activeElement !== el) return
      e.preventDefault()
      zoom(e.deltaY > 0 ? 1.2 : 1 / 1.2, place(e))
    }
    el.addEventListener('wheel', wheel, { passive: false })
    return () => el.removeEventListener('wheel', wheel)
  })
  // Goes to what an answer is about.
  useEffect(() => {
    const pts = [...routes.flatMap((r) => r.line), ...pins.filter((p) => p.tone !== 'seen').map((p) => [p.x, p.y] as [number, number])]
    if (!pts.length) return
    const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1])
    const w = Math.max(1100, (Math.max(...xs) - Math.min(...xs)) * 1.5, ((Math.max(...ys) - Math.min(...ys)) * 1.5 * width) / height)
    setBox(hold({ w, x: (Math.min(...xs) + Math.max(...xs)) / 2 - w / 2, y: (Math.min(...ys) + Math.max(...ys)) / 2 - (w * height) / width / 2 }))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [focus])
  const h = (box.w * height) / width, u = box.w / Math.max(px, 1)
  const path = (r: Route) => 'M' + r.line.map((p) => p.join(' ')).join('L')
  return (
    <div className="relative overflow-hidden rounded-xl border border-line bg-panel">
      <svg ref={svg} viewBox={`${box.x} ${box.y} ${box.w} ${h}`} className="block w-full touch-none cursor-crosshair focus-visible:outline-2 focus-visible:outline-brand focus-visible:-outline-offset-2" style={{ aspectRatio: `${width}/${height}` }}
        role="img" aria-label={label} tabIndex={0}
        onKeyDown={(e) => {
          const d = box.w / 8, go: Record<string, [number, number]> = { ArrowLeft: [-d, 0], ArrowRight: [d, 0], ArrowUp: [0, -d], ArrowDown: [0, d] }
          if (go[e.key]) { e.preventDefault(); setBox((b) => hold({ ...b, x: b.x + go[e.key][0], y: b.y + go[e.key][1] })) }
          if (e.key === '+' || e.key === '=') zoom(1 / 1.4)
          if (e.key === '-') zoom(1.4)
        }}
        onPointerDown={(e) => { fingers.current.set(e.pointerId, { x: e.clientX, y: e.clientY }); if (fingers.current.size === 1) moved.current = 0; e.currentTarget.setPointerCapture(e.pointerId) }}
        onPointerMove={(e) => {
          const f = fingers.current, was = f.get(e.pointerId)
          if (!was) return
          const r = svg.current!.getBoundingClientRect(), dx = e.clientX - was.x, dy = e.clientY - was.y
          moved.current += Math.hypot(dx, dy)
          if (f.size === 1) setBox((b) => hold({ ...b, x: b.x - (dx / r.width) * b.w, y: b.y - (dy / r.width) * b.w }))
          else {
            const other = [...f.entries()].find(([id]) => id !== e.pointerId)![1]
            const a = Math.hypot(was.x - other.x, was.y - other.y), c = Math.hypot(e.clientX - other.x, e.clientY - other.y)
            if (a > 0 && c > 0) zoom(a / c, place({ clientX: (e.clientX + other.x) / 2, clientY: (e.clientY + other.y) / 2 }))
          }
          f.set(e.pointerId, { x: e.clientX, y: e.clientY })
        }}
        onPointerUp={(e) => { const one = fingers.current.size === 1; fingers.current.delete(e.pointerId); if (one && moved.current < 6 && onPick) { const p = place(e); onPick(p.x, p.y) } }}
        onPointerCancel={(e) => fingers.current.delete(e.pointerId)}>
        <image href="./ground.png" x={0} y={0} width={width} height={height} preserveAspectRatio="none" />
        {water && <image href={water} x={0} y={0} width={width} height={height} preserveAspectRatio="none" style={{ imageRendering: box.w < 1300 ? 'pixelated' : 'auto' }} />}
        {routes.map((r) => (
          <g key={r.which} fill="none" strokeLinejoin="round" strokeLinecap="round">
            <path d={path(r)} stroke="#fff" strokeWidth={9 * u} />
            <path d={path(r)} stroke={r.which === 'careful' ? '#146c43' : '#c2410c'} strokeWidth={5 * u} strokeDasharray={r.which === 'careful' || routes.length === 1 ? undefined : `${9 * u} ${8 * u}`} />
          </g>
        ))}
        {pins.map((p) => (
          <g key={p.name} transform={`translate(${p.x} ${p.y}) scale(${u})`} style={{ pointerEvents: 'none' }}>
            <circle r={p.tone === 'seen' ? 9 : 7} fill={p.tone === 'seen' ? 'none' : '#ffd21f'} stroke="#101c33" strokeWidth={2.5} />
            <text x={0} y={-13} textAnchor={p.x < box.x + box.w * 0.15 ? 'start' : p.x > box.x + box.w * 0.85 ? 'end' : 'middle'} fontSize={13} fontWeight={650} fill="#101c33" stroke="#fff" strokeWidth={4} paintOrder="stroke">{p.name}</text>
          </g>
        ))}
        {children}
      </svg>
      <div className="absolute right-2 top-2 flex flex-col gap-1">
        {[{ t: 'Closer', I: Plus, f: () => zoom(1 / 1.5) }, { t: 'Further away', I: Minus, f: () => zoom(1.5) }, { t: 'Whole map', I: RotateCcw, f: () => setBox({ x: 0, y: 0, w: width }) }].map(({ t, I, f }) => (
          <button key={t} type="button" aria-label={t} title={t} onClick={f} className="h-9 w-9 grid place-items-center rounded-lg bg-white border border-line hover:bg-panel focus-ring cursor-pointer"><I size={16} aria-hidden /></button>
        ))}
      </div>
    </div>
  )
}
