import clsx from 'clsx'
import { CheckCircle2 } from 'lucide-react'
import type { ReactNode } from 'react'

export function Section({ title, note, action, children, className }: { title: string; note?: ReactNode; action?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={clsx('card p-4', className)}>
      <div className="flex flex-wrap items-start gap-3 mb-3">
        <div className="min-w-0">
          <h2 className="font-semibold text-base">{title}</h2>
          {note && <p className="text-sm text-ink-soft mt-0.5 max-w-prose">{note}</p>}
        </div>
        {action && <div className="ml-auto shrink-0">{action}</div>}
      </div>
      {children}
    </section>
  )
}
export function PageHead({ title, children, action }: { title: string; children?: ReactNode; action?: ReactNode }) {
  return (
    <div className="flex flex-wrap items-end gap-4 mb-5">
      <div className="max-w-3xl">
        <h1 className="text-2xl font-semibold">{title}</h1>
        {children && <p className="text-[15px] text-ink-soft mt-1">{children}</p>}
      </div>
      {action && <div className="ml-auto flex flex-wrap gap-2">{action}</div>}
    </div>
  )
}
export function Spinner({ label = 'Loading' }: { label?: string }) {
  return (
    <div role="status" className="flex items-center gap-2 text-sm text-ink-soft py-6">
      <span className="h-4 w-4 rounded-full border-2 border-brand border-t-transparent animate-spin" /> {label}
    </div>
  )
}
export function ErrorBox({ error }: { error: unknown }) {
  return error ? <div role="alert" className="rounded-md bg-danger-soft text-danger text-sm px-3 py-2">{error instanceof Error ? error.message : String(error)}</div> : null
}
export function Good({ children }: { children: ReactNode }) {
  return <div role="status" className="flex gap-2 items-start rounded-md bg-good-soft text-good text-sm px-3 py-2"><CheckCircle2 size={16} className="mt-0.5 shrink-0" aria-hidden /><div>{children}</div></div>
}
export function Chip({ tone = 'plain', children }: { tone?: 'plain' | 'good' | 'warn' | 'danger' | 'brand'; children: ReactNode }) {
  return <span className={clsx('chip', { plain: 'bg-panel text-ink-soft', good: 'bg-good-soft text-good', warn: 'bg-warn-soft text-warn', danger: 'bg-danger-soft text-danger', brand: 'bg-brand-soft text-brand' }[tone])}>{children}</span>
}
export function Key({ items }: { items: { colour: string; label: string; kind?: 'line' | 'dash' | 'box' }[] }) {
  return (
    <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-soft mb-2">
      {items.map((i) => (
        <span key={i.label} className="inline-flex items-center gap-1.5">
          {i.kind === 'box' ? <span className="h-2.5 w-2.5 rounded-sm" style={{ background: i.colour }} aria-hidden />
            : <span className="w-4 border-t-2" style={{ borderColor: i.colour, borderStyle: i.kind === 'dash' ? 'dashed' : 'solid' }} aria-hidden />}
          {i.label}
        </span>
      ))}
    </div>
  )
}
/** Horizontal bars with the figures written beside them, so nothing depends on colour or hovering. */
export function Bars({ rows, max, colour = '#1f5ea8' }: { rows: { label: string; value: number; text: string; note?: string }[]; max?: number; colour?: string }) {
  const top = max ?? Math.max(...rows.map((r) => r.value), 1e-9)
  return (
    <ul className="space-y-2.5">
      {rows.map((r) => (
        <li key={r.label} title={`${r.label}: ${r.text}`}>
          <div className="flex text-sm gap-2"><span>{r.label}</span><span className="ml-auto font-medium">{r.text}</span>{r.note && <span className="text-ink-soft w-24 text-right">{r.note}</span>}</div>
          <div className="h-2 mt-1 rounded-sm bg-panel"><div className="h-2 rounded-r-sm" style={{ width: `${Math.min(100, (100 * r.value) / top)}%`, background: colour }} /></div>
        </li>
      ))}
    </ul>
  )
}
export const axis = { tick: { fontSize: 11, fill: '#4b5870' }, tickLine: false, axisLine: { stroke: '#cfd5da' } } as const
export const tip = { contentStyle: { borderRadius: 8, border: '1px solid #cfd5da', fontSize: 12 }, labelStyle: { fontWeight: 600, color: '#14203a' }, itemStyle: { color: '#14203a' } } as const
export function Slider({ label, value, min, max, step = 1, unit, onChange, hint }: { label: string; value: number; min: number; max: number; step?: number; unit?: string; onChange: (v: number) => void; hint?: string }) {
  return (
    <label className="block text-sm">
      <span className="flex justify-between gap-2"><span>{label}</span><span className="font-medium whitespace-nowrap">{value}{unit}</span></span>
      <input type="range" className="w-full accent-brand" min={min} max={max} step={step} value={value} aria-valuetext={`${value}${unit ?? ''}`} onChange={(e) => onChange(+e.target.value)} />
      {hint && <span className="block text-xs text-ink-soft">{hint}</span>}
    </label>
  )
}
export function Stat({ label, value, note }: { label: string; value: ReactNode; note?: ReactNode }) {
  return <div><dt className="text-xs text-ink-soft">{label}</dt><dd className="text-lg font-semibold leading-tight">{value}</dd>{note && <dd className="text-xs text-ink-soft">{note}</dd>}</div>
}
