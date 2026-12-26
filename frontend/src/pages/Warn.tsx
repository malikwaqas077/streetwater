import { useState } from 'react'
import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis, ZAxis } from 'recharts'
import type { Bin } from '../api/client'
import { axis, Bars, ErrorBox, Key, PageHead, Section, Spinner, tip } from '../components/ui'
import { useResults, useStart } from '../lib/hooks'

const pc = (v: number) => `${Math.round(v * 100)}%`
function Reliability({ bins, colour }: { bins: Bin[]; colour: string }) {
  return (
    <>
      <div className="h-64"><ResponsiveContainer><ScatterChart margin={{ top: 8, right: 12, bottom: 22, left: 4 }}>
        <CartesianGrid stroke="#e7eaec" /><XAxis type="number" dataKey="said" domain={[0, 1]} tickFormatter={pc} {...axis} label={{ value: 'Chance the forecast gave', position: 'insideBottom', offset: -12, fontSize: 12, fill: '#4b5870' }} />
        <YAxis type="number" dataKey="came" domain={[0, 1]} tickFormatter={pc} {...axis} width={44} /><ZAxis dataKey="n" range={[60, 320]} />
        <ReferenceLine segment={[{ x: 0, y: 0 }, { x: 1, y: 1 }]} stroke="#4b5870" strokeDasharray="4 4" /><Tooltip {...tip} formatter={(v, k) => (k === 'n' ? Number(v).toLocaleString('en-GB') : pc(Number(v)))} />
        <Scatter data={bins} fill={colour} isAnimationActive={false} />
      </ScatterChart></ResponsiveContainer></div>
      <table className="w-full mt-1"><thead><tr><th className="th">Chance given</th><th className="th">Then flooded</th><th className="th">Cases</th></tr></thead><tbody>{bins.map((b) => <tr key={b.said} className="border-t border-line"><td className="td">{pc(b.said)}</td><td className="td">{pc(b.came)}</td><td className="td">{b.n.toLocaleString('en-GB')}</td></tr>)}</tbody></table>
    </>
  )
}
export function WarnPage() {
  const start = useStart(), r = useResults()
  const [key, setKey] = useState('monsoon'), [i, setI] = useState(4)
  if (start.isPending || r.isPending) return <Spinner />
  if (start.error || r.error) return <ErrorBox error={start.error ?? r.error} />
  const w = r.data!.warnings[key], c = w.cost[i], best = Math.min(c.always, c.never, c.one, c.many)
  return (
    <div>
      <PageHead title="How sure do you have to be before you warn a street?" action={<label className="text-sm">Forecast <select className="input mt-1 min-w-72" value={key} onChange={(e) => setKey(e.target.value)}>{start.data!.forecasts.map((f) => <option key={f.key} value={f.key}>{f.name}</option>)}</select></label>}>
        A chance is only useful if it leads to a choice. Here each version of the afternoon takes a turn as what really happens, and the other {start.data!.forecasts[0].many - 1} are the forecast. A street counts as flooded from 30 cm. On average that is {w.flooded} of the {w.streets} streets where it can happen.
      </PageHead>
      <div className="grid gap-5 lg:grid-cols-2 items-start">
        <Section title="What a warning costs and what it saves" note="A warning costs something each time: shops close, buses turn round, people stop listening. A flood nobody was warned of costs more. How much more?">
          <p className="text-sm font-medium mb-1.5">A warning costs this share of the damage it prevents:</p>
          <div className="flex flex-wrap gap-1.5 mb-4" role="group" aria-label="Choose the share">{w.cost.map((x, k) => <button key={x.ratio} type="button" aria-pressed={k === i} onClick={() => setI(k)} className={`rounded-lg px-2.5 py-1.5 text-sm focus-ring cursor-pointer ${k === i ? 'bg-night text-white' : 'bg-panel'}`}>{pc(x.ratio)}</button>)}</div>
          <Bars max={Math.max(c.always, c.never, c.one, c.many)} rows={[
            { label: `Warn when the chance is ${pc(c.ratio)} or more`, value: c.many, text: c.many.toFixed(3) }, { label: 'Follow a single forecast', value: c.one, text: c.one.toFixed(3) },
            { label: 'Always warn every street', value: c.always, text: c.always.toFixed(3) }, { label: 'Never warn', value: c.never, text: c.never.toFixed(3) }]} />
          <p className="text-sm mt-3">Average cost for one street, where 1 is a flood without warning. {best === c.many ? 'Using the chance is cheapest here.' : best === c.always ? 'Warning everybody is cheapest here: the warning is so cheap that the forecast adds nothing.' : 'Another rule is cheaper here.'}</p>
          <div className="h-60 mt-4"><ResponsiveContainer><LineChart data={w.cost} margin={{ top: 8, right: 12, bottom: 22, left: 4 }}><CartesianGrid stroke="#e7eaec" vertical={false} /><XAxis type="number" dataKey="ratio" domain={[0, 0.7]} tickFormatter={pc} {...axis} label={{ value: 'Cost of a warning', position: 'insideBottom', offset: -12, fontSize: 12, fill: '#4b5870' }} /><YAxis {...axis} width={40} /><Tooltip {...tip} labelFormatter={(v) => `A warning costs ${pc(Number(v))}`} />
            <Line dataKey="many" name="Use the chance" stroke="#1f5ea8" strokeWidth={2.5} dot={false} isAnimationActive={false} /><Line dataKey="one" name="A single forecast" stroke="#c2410c" strokeWidth={2} strokeDasharray="6 4" dot={false} isAnimationActive={false} /><Line dataKey="always" name="Always" stroke="#4b5870" strokeWidth={1.5} strokeDasharray="2 3" dot={false} isAnimationActive={false} /></LineChart></ResponsiveContainer></div>
          <Key items={[{ colour: '#1f5ea8', label: 'Use the chance' }, { colour: '#c2410c', label: 'A single forecast', kind: 'dash' }, { colour: '#4b5870', label: 'Always warn', kind: 'dash' }]} />
        </Section>
        <Section title="Streets warned, floods caught, floods missed" note="Average for one afternoon.">
          <table className="w-full"><thead><tr><th className="th">Warn from a chance of</th><th className="th text-right">Streets warned</th><th className="th text-right">Of these flooded</th><th className="th text-right">Flooded without warning</th></tr></thead>
            <tbody>{w.table.map((t) => <tr key={t.at} className="border-t border-line"><td className="td">{t.at}%</td><td className="td text-right">{t.warned}</td><td className="td text-right">{t.right}</td><td className="td text-right font-medium">{t.missed}</td></tr>)}</tbody></table>
          <p className="text-sm mt-3">The assistant does not make this choice. It gives the chance, and people who answer for the street decide.</p>
        </Section>
        <Section title="When the forecast is honest" note="If it says 30%, does it flood 30% of the time? Points on the dashed line are right. Each version is tested against the others, so this checks the arithmetic. It cannot check the weather."><Reliability bins={w.bins} colour="#1f5ea8" /></Section>
        <Section title="When the weather forecast misses the big storms" note="The same, but the forecast is made only from the drier two thirds of the versions and one of the wettest third happens. Points above the line are floods that came more often than it said."><Reliability bins={w.fooled} colour="#c2410c" /></Section>
      </div>
    </div>
  )
}
