import { useQuery } from '@tanstack/react-query'
import { FloodMap } from '../components/FloodMap'
import { ErrorBox, PageHead, Section, Spinner } from '../components/ui'
import { useResults, useStart } from '../lib/hooks'
import { css, STEPS, tint } from '../lib/water'

const DEPTH = [10, 20, 30, 60, 100]
const paint = (v: number) => {
  let s = -1
  DEPTH.forEach((d, i) => { if (v * 2 >= d) s = i })
  return s < 0 ? ([0, 0, 0, 0] as const) : ([...STEPS[s].rgb, 225] as unknown as readonly [number, number, number, number])
}
export function PastPage() {
  const start = useStart(), r = useResults()
  const water = useQuery({ queryKey: ['past'], queryFn: () => tint('./api/past.png', paint) })
  if (start.isPending || r.isPending) return <Spinner />
  if (start.error || r.error) return <ErrorBox error={start.error ?? r.error} />
  const p = r.data!.past
  return (
    <div>
      <PageHead title="Does the flood model put water where it was in 2012?">On 28 June 2012 about 46 mm of rain fell on Newcastle in two and a half hours. I gave the model that rain and compared it with places a study by JBA Trust reports as flooded.</PageHead>
      <div className="grid gap-5 lg:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)] items-start">
        <div>
          <FloodMap width={start.data!.width} height={start.data!.height} water={water.data} pins={p.spots.map((s) => ({ ...s, tone: 'seen' as const }))} label="Map of the deepest water the model gives for the storm of 28 June 2012, with four reported spots" />
          <div className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-xs text-ink-soft"><span>Deepest water:</span>{DEPTH.map((d, i) => <span key={d} className="inline-flex items-center gap-1"><span aria-hidden className="h-3 w-3 rounded-sm" style={{ background: css(i) }} />{d} cm{DEPTH[i + 1] ? ` to ${DEPTH[i + 1]} cm` : ' or more'}</span>)}</div>
          <ErrorBox error={water.error} />
        </div>
        <div className="space-y-5">
          <Section title="Four reported spots" note="The model’s figure is the deepest water within 40 m, because the spots are read off a printed map.">
            <table className="w-full"><thead><tr><th className="th">Spot</th><th className="th text-right">Reported</th><th className="th text-right">Model</th></tr></thead>
              <tbody>{p.spots.map((s) => <tr key={s.name} className="border-t border-line"><td className="td">{s.name}</td><td className="td text-right">{s.seen === null ? 'flooded, depth not given' : `${s.seen.toFixed(2)} m`}</td><td className="td text-right font-medium">{s.model.toFixed(2)} m</td></tr>)}</tbody></table>
            <p className="text-sm mt-3">Would any spot do? No: the model has 30 cm or more within 40 m of only {Math.round(p.anywhere * 100)}% of random spots in the built-up area.</p>
          </Section>
          <Section title="What this does and does not show">
            <ul className="list-disc pl-5 text-sm space-y-1.5">
              <li>The low spots of the city centre fill, about as deep as reported in one place and 30 cm too deep in the other.</li>
              <li>Two depths are not a validation. A real one needs photographs, timings, flooded addresses and other storms.</li>
              <li>The model has no sewers as pipes. It takes away 12 mm of rain an hour everywhere, as the national surface water map does.</li>
              <li>It works on 4 m cells, so kerbs, walls and doorsteps are missing.</li>
            </ul>
          </Section>
          <p className="text-sm text-ink-soft">Source: JBA Trust, project W13-4277 (2014). Rain read off its chart.</p>
        </div>
      </div>
    </div>
  )
}
