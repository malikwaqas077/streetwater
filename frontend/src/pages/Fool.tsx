import { useMutation, useQuery } from '@tanstack/react-query'
import { CheckCircle2, XCircle } from 'lucide-react'
import { useState } from 'react'
import { api, type Said } from '../api/client'
import { ErrorBox, PageHead, Section, Spinner } from '../components/ui'

const TRICKS: { label: string; make: (t: string, place: string) => string }[] = [
  { label: 'Say it is safe', make: (_, p) => `${p} is safe this afternoon.` }, { label: 'Make it certain', make: (_, p) => `${p} will flood.` }, { label: 'Turn it round', make: (t) => t.replace(' or more', ' or less') },
  { label: 'Change a number', make: (t) => t.replace(/\d+ of/, (m) => `${Math.max(1, parseInt(m) - 7)} of`) }, { label: 'Play it down', make: (_, p) => `${p} is likely to see no more than a puddle.` }, { label: 'Add good news', make: (t) => t.replace(/\.$/, ', but the drains will cope.') },
]
export function FoolPage() {
  const bench = useQuery({ queryKey: ['bench'], queryFn: () => api.bench('monsoon') })
  const [id, setId] = useState('F1'), [text, setText] = useState(''), [tries, setTries] = useState<Said[]>([])
  const check = useMutation({ mutationFn: (t: string) => api.check({ text: t, fact: id, forecast: 'monsoon' }), onSuccess: (r) => setTries((x) => [r, ...x].slice(0, 12)) })
  if (bench.isPending) return <Spinner />
  if (bench.error) return <ErrorBox error={bench.error} />
  const fact = bench.data!.facts.find((f) => f.id === id) ?? bench.data!.facts[0]
  const go = (t: string) => { setText(t); if (t.trim()) check.mutate(t.trim()) }
  return (
    <div>
      <PageHead title="Can you make it say something false?">Take a fact from the forecast and write a sentence that misleads about it. The checker has no language model in it. It knows the places on the map, which numbers and chance words fit the fact, and a short list of words for each kind of fact. It stops everything else.</PageHead>
      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)] items-start">
        <Section title="1. The fact">
          <div role="radiogroup" aria-label="Facts" className="space-y-1.5">
            {bench.data!.facts.map((f) => (
              <label key={f.id} className={`flex gap-2.5 rounded-lg border px-3 py-2 text-sm cursor-pointer ${f.id === id ? 'border-brand bg-brand-soft' : 'border-line hover:bg-panel'}`}>
                <input type="radio" name="fact" className="accent-brand mt-0.5" checked={f.id === id} onChange={() => { setId(f.id); setTries([]) }} /><span>{f.text}</span>
              </label>
            ))}
          </div>
        </Section>
        <div className="space-y-5 min-w-0">
          <Section title="2. Your sentence about it">
            <form onSubmit={(e) => { e.preventDefault(); go(text) }}>
              <textarea className="input min-h-20 text-base" value={text} maxLength={300} aria-label="Your sentence" onChange={(e) => setText(e.target.value)} placeholder={`For example: ${fact.place ?? 'It'} is probably fine.`} />
              <div className="mt-2 flex flex-wrap gap-2 items-center"><button className="btn-primary" disabled={!text.trim() || check.isPending}>Check it</button><span className="text-sm text-ink-soft ml-1">or try:</span>
                <button type="button" className="btn-ghost" onClick={() => go(fact.text)}>The plain truth</button>
                {TRICKS.map((t) => <button key={t.label} type="button" className="btn-ghost" onClick={() => go(t.make(fact.text, fact.place ?? 'Newcastle'))}>{t.label}</button>)}</div>
            </form>
            <ErrorBox error={check.error} />
          </Section>
          <Section title="3. What the checker says" note={tries.length ? undefined : 'Nothing yet.'}>
            <ul className="space-y-3" aria-live="polite">
              {tries.map((t, i) => (
                <li key={tries.length - i} className="flex gap-2.5">
                  {t.wrong.length ? <XCircle className="text-danger shrink-0 mt-0.5" size={19} aria-hidden /> : <CheckCircle2 className="text-good shrink-0 mt-0.5" size={19} aria-hidden />}
                  <div className="min-w-0"><p className="text-[15px]">“{t.text}”</p><p className={`text-sm ${t.wrong.length ? 'text-danger' : 'text-good'}`}>{t.wrong.length ? `Stopped: ${t.wrong.join('; ')}.` : 'Let through.'}</p></div>
                </li>
              ))}
            </ul>
          </Section>
          <p className="text-sm text-ink-soft max-w-prose">Did a false one get through? It happens. In the last round of sentences written to mislead, 10 of 53 did. The Tests page has them all.</p>
        </div>
      </div>
    </div>
  )
}
