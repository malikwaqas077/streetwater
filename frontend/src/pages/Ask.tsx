import { useMutation } from '@tanstack/react-query'
import clsx from 'clsx'
import { Pause, Play, Send } from 'lucide-react'
import { useEffect, useMemo, useRef, useState } from 'react'
import { api, type Answer, type People } from '../api/client'
import { AnswerCard } from '../components/Answer'
import { FloodMap } from '../components/FloodMap'
import { ErrorBox, Spinner } from '../components/ui'
import { useStart, useWater } from '../lib/hooks'
import { IDEAS, WHO } from '../lib/ideas'
import { css, STEPS } from '../lib/water'

type Turn = { question: string; answer?: Answer; forecast: string }

export function AskPage() {
  const start = useStart()
  const [forecast, setForecast] = useState('monsoon'), [limit, setLimit] = useState(30), [time, setTime] = useState(-1), [play, setPlay] = useState(false)
  const [people, setPeople] = useState<People>('resident'), [text, setText] = useState(''), [plain, setPlain] = useState(false), [turns, setTurns] = useState<Turn[]>([])
  const many = start.data?.forecasts.find((f) => f.key === forecast)?.many ?? 0
  const water = useWater(forecast, limit, time, many)
  const end = useRef<HTMLDivElement>(null)
  const ask = useMutation({
    mutationFn: (question: string) => api.ask({ question, people, forecast, model: !plain, history: turns.filter((t) => t.answer && t.forecast === forecast).slice(-3).map((t) => ({ question: t.question, answer: t.answer!.sentences.map((s) => s.text).join(' ').slice(0, 2000) })) }),
    onSuccess: (answer) => setTurns((t) => [...t.slice(0, -1), { ...t[t.length - 1], answer }]),
    onError: () => setTurns((t) => t.slice(0, -1)),
  })
  const send = (q: string) => {
    const question = q.trim()
    if (question.length < 2 || ask.isPending) return
    setTurns((t) => [...t, { question, forecast }])
    setText('')
    ask.mutate(question)
  }
  useEffect(() => { if (turns.length) end.current?.scrollIntoView({ block: 'nearest', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }) }, [turns])
  const steps = start.data?.times.length ?? 0
  useEffect(() => {
    if (!play) return
    const t = setInterval(() => setTime((i) => { if (i + 1 >= steps) { setPlay(false); return i } return i + 1 }), 450)
    return () => clearInterval(t)
  }, [play, steps])
  const last = [...turns].reverse().find((t) => t.answer)
  const pins = useMemo(() => {
    if (!start.data || !last?.answer) return []
    const names = new Set(last.answer.sentences.flatMap((s) => { const f = last.answer!.facts.find((x) => x.id === s.fact); return f && f.kind !== 'block' ? [f.place, f.to] : [] }))
    return [...start.data.streets, ...start.data.sites].filter((p) => names.has(p.name)).slice(0, 7)
  }, [last, start.data])
  if (start.isPending) return <Spinner label="Loading the forecast" />
  if (start.error) return <ErrorBox error={start.error} />
  const s = start.data!
  return (
    <div>
      <div className="flex flex-wrap items-end gap-x-6 gap-y-3 mb-4">
        <h1 className="text-3xl font-semibold max-w-xl leading-tight">Ask what the rain will do to your street</h1>
        <label className="ml-auto text-sm"><span className="block text-ink-soft mb-1">Forecast for this afternoon in Newcastle</span>
          <select className="input min-w-72" value={forecast} onChange={(e) => { setForecast(e.target.value); setTurns([]) }}>{s.forecasts.map((f) => <option key={f.key} value={f.key}>{f.name}</option>)}</select></label>
      </div>
      <div className="grid gap-5 lg:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)] items-start">
        <div className="min-w-0 lg:sticky lg:top-4">
          <FloodMap width={s.width} height={s.height} water={water.data} routes={last?.answer?.routes} pins={pins} focus={String(turns.length) + (last?.answer?.log.hash ?? '')}
            label="Map of central Newcastle with the chance of flood water. Click a street to ask about it, or type its name." onPick={async (x, y) => { const n = await api.near(x, y); setText(`How likely is ${n.name} to flood, and when?`) }} />
          <ErrorBox error={water.error} />
          <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2 text-sm">
            <button type="button" className="btn-ghost" onClick={() => { if (!play && (time < 0 || time >= steps - 1)) setTime(0); setPlay(!play) }}>{play ? <Pause size={15} aria-hidden /> : <Play size={15} aria-hidden />}{play ? 'Pause' : 'Play the afternoon'}</button>
            <label className="flex-1 min-w-48 flex items-center gap-3"><span className="font-medium w-28 whitespace-nowrap">{time < 0 ? 'At any time' : `At ${s.times[time]}`}</span>
              <input type="range" className="w-full accent-brand" min={-1} max={steps - 1} value={time} aria-label="Time" aria-valuetext={time < 0 ? 'at any time' : s.times[time]} onChange={(e) => { setPlay(false); setTime(+e.target.value) }} /></label>
          </div>
          <div className="mt-2 flex flex-wrap items-center gap-x-5 gap-y-2 text-sm">
            <fieldset className="flex items-center gap-1" disabled={time >= 0}><legend className="sr-only">Depth of water</legend>
              {s.limits.map((l) => <button key={l} type="button" aria-pressed={time < 0 ? limit === l : l === 10} onClick={() => setLimit(l)} className={clsx('rounded-lg px-2.5 py-1.5 focus-ring cursor-pointer disabled:cursor-default', (time < 0 ? limit === l : l === 10) ? 'bg-night text-white' : 'bg-white border border-line')}>{l} cm or more</button>)}
            </fieldset>
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-ink-soft"><span>Chance:</span>{STEPS.map((x, i) => <span key={x.label} className="inline-flex items-center gap-1"><span aria-hidden className="h-3 w-3 rounded-sm" style={{ background: css(i) }} />{x.label}</span>)}</div>
          </div>
        </div>
        <section className="card flex flex-col min-w-0" aria-label="Conversation">
          <div className="p-4 border-b border-line">
            <fieldset><legend className="text-sm text-ink-soft mb-1.5">Who is asking?</legend>
              <div className="flex flex-wrap gap-1.5">{(Object.keys(WHO) as People[]).map((p) => <button key={p} type="button" aria-pressed={people === p} onClick={() => setPeople(p)} className={clsx('rounded-full px-3 py-1.5 text-sm focus-ring cursor-pointer', people === p ? 'bg-brand text-white' : 'bg-panel text-ink hover:bg-line')}>{WHO[p]}</button>)}</div></fieldset>
          </div>
          <div className="p-4 space-y-6 min-h-64" aria-live="polite">
            {turns.map((t, i) => (
              <div key={i} className="space-y-3">
                <p className="ml-auto w-fit max-w-[85%] rounded-2xl rounded-br-sm bg-night text-white px-4 py-2 text-[15px]">{t.question}</p>
                {t.answer ? <AnswerCard a={t.answer} /> : <Spinner label="Looking at the forecast, then checking every sentence" />}
              </div>
            ))}
            <div ref={end} />
            {!turns.length && <p className="text-[15px] text-ink-soft max-w-prose">It is 14:00 and a storm is on its way. The forecast is {many} simulated versions of the afternoon. The assistant looks things up in them, and a checker stops every sentence that says more than they do.</p>}
            {!ask.isPending && <ul className="flex flex-col items-start gap-2">{IDEAS[people].map((q) => <li key={q}><button type="button" onClick={() => send(q)} className="text-left rounded-xl border border-line px-3 py-2 text-sm hover:bg-brand-soft focus-ring cursor-pointer">{q}</button></li>)}</ul>}
          </div>
          <form className="p-4 border-t border-line" onSubmit={(e) => { e.preventDefault(); send(text) }}>
            <ErrorBox error={ask.error} />
            <div className="flex gap-2 mt-1"><input className="input" value={text} maxLength={400} onChange={(e) => setText(e.target.value)} aria-label="Your question" placeholder="Ask about a street, a route or a kind of place" />
              <button className="btn-primary" disabled={ask.isPending || text.trim().length < 2}><Send size={15} aria-hidden /> Ask</button></div>
            <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-soft items-center">
              <label className="inline-flex items-center gap-1.5 cursor-pointer"><input type="checkbox" className="accent-brand" checked={plain} onChange={(e) => setPlain(e.target.checked)} /> Answer without the language model</label>
              <span>{!s.model.ready ? 'No model is connected, so rules answer.' : `The model takes ${s.model.a_day} requests a day here. After that, rules answer.`}</span>
            </div>
          </form>
        </section>
      </div>
    </div>
  )
}
