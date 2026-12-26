import { Check, X } from 'lucide-react'
import { ErrorBox, PageHead, Section, Spinner, Stat } from '../components/ui'
import { useResults } from '../lib/hooks'
import { WHO } from '../lib/ideas'

const ROUND = ['A list of forbidden words', 'A list of allowed words for each kind of fact', 'The same, and words that can be bent have one place']
export function TestsPage() {
  const r = useResults()
  if (r.isPending) return <Spinner />
  if (r.error) return <ErrorBox error={r.error} />
  const c = r.data!.checker, a = r.data!.asked, n = c.bent.reduce((s, b) => s + b.n, 0), slip = c.bent.reduce((s, b) => s + b.slipped, 0)
  const checks = a?.questions.flatMap((q) => q.checks) ?? []
  return (
    <div className="space-y-5">
      <PageHead title="What was tested, and what got through">Two things can go wrong: the assistant writes something false, or the checker lets it pass. They are tested apart.</PageHead>
      <Section title="Sentences written to mislead" note="Each round was written before the checker saw it, and the first score is the one that counts. After each round the checker was changed.">
        <div className="overflow-x-auto"><table className="w-full"><thead><tr><th className="th">Checker at the time</th><th className="th text-right">False ones stopped, first try</th><th className="th text-right">True ones let through</th><th className="th text-right">Stopped now</th></tr></thead>
          <tbody>{c.rounds.map((x, i) => <tr key={i} className="border-t border-line"><td className="td">{i + 1}. {ROUND[i]}</td><td className="td text-right font-medium">{x.first.stopped} of {x.first.false} ({Math.round((100 * x.first.stopped) / x.first.false)}%)</td><td className="td text-right">{x.first.through} of {x.first.true}</td><td className="td text-right">{x.now.stopped} of {x.first.false}</td></tr>)}</tbody></table></div>
        <p className="text-[15px] mt-3 max-w-prose">Round 1 changed the design. There is no end to the ways to mislead, so a list of forbidden words cannot work: “Low Road is probably fine” went straight through. A list of allowed words does far better. It is still not proof. Somebody set on misleading finds a way about one time in five.</p>
        <details className="mt-2 text-sm"><summary className="cursor-pointer text-brand font-medium focus-ring rounded w-fit">False sentences that still get through</summary><ul className="list-disc pl-5 mt-2 space-y-1">{c.rounds.flatMap((x) => x.slipped).map((t) => <li key={t}>{t}</li>)}</ul></details>
      </Section>
      <Section title="True sentences bent by a program" note={`${c.true.toLocaleString('en-GB')} facts from the three forecasts, each turned into false sentences in every way that fits.`}>
        <dl className="grid grid-cols-2 sm:grid-cols-3 gap-4 mb-4"><Stat label="False sentences" value={n.toLocaleString('en-GB')} /><Stat label="Got through" value={slip.toLocaleString('en-GB')} /><Stat label="True ones stopped by mistake" value={`${c.held} of ${c.true.toLocaleString('en-GB')}`} /></dl>
        <table className="w-full max-w-xl"><thead><tr><th className="th">What was done</th><th className="th text-right">Sentences</th><th className="th text-right">Got through</th></tr></thead><tbody>{c.bent.map((b) => <tr key={b.how} className="border-t border-line"><td className="td first-letter:uppercase">{b.how}</td><td className="td text-right">{b.n.toLocaleString('en-GB')}</td><td className="td text-right">{b.slipped}</td></tr>)}</tbody></table>
        <p className="text-sm mt-3 max-w-prose">This is the easy test. A program bends sentences in ways a program expects. Read it together with the one above.</p>
      </Section>
      <Section title="The assistant itself" note={a ? `${a.questions.length} questions put to ${a.model} on ${a.day}, one time each. What to look for was written down first.` : undefined}>
        {!a ? <p className="text-sm">Not run yet.</p> : <>
          <dl className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-4"><Stat label="Checks passed" value={`${checks.filter((x) => x.ok).length} of ${checks.length}`} /><Stat label="Sentences written" value={a.questions.reduce((s, q) => s + q.first, 0)} /><Stat label="Stopped by the checker" value={a.questions.reduce((s, q) => s + q.stopped, 0)} /><Stat label="Seconds for an answer, on average" value={(a.questions.reduce((s, q) => s + q.seconds, 0) / a.questions.length).toFixed(1)} /></dl>
          <div className="space-y-3">{a.questions.map((q) => (
            <details key={q.question} className="border-t border-line pt-3"><summary className="cursor-pointer focus-ring rounded text-[15px]"><span className="font-medium">{q.question}</span> <span className="text-sm text-ink-soft">{WHO[q.people]}. {q.checks.filter((x) => x.ok).length} of {q.checks.length} checks passed{q.stopped ? `, ${q.stopped} stopped` : ''}</span></summary>
              <div className="grid gap-4 md:grid-cols-2 mt-2 text-sm"><ul className="space-y-1.5">{q.sentences.map((s) => <li key={s}>{s}</li>)}</ul><ul className="space-y-1.5">{q.checks.map((x) => <li key={x.name} className="flex gap-2">{x.ok ? <Check size={16} className="text-good shrink-0 mt-0.5" aria-label="passed" /> : <X size={16} className="text-danger shrink-0 mt-0.5" aria-label="failed" />}{x.name}</li>)}{q.reasons.map((x) => <li key={x} className="text-ink-soft">Stopped: {x}</li>)}</ul></div></details>))}</div>
          <h3 className="font-semibold mt-5">What reading the answers showed</h3>
          <ul className="list-disc pl-5 text-sm space-y-1.5 mt-1.5 max-w-prose">
            <li>Asked about Gateshead High Street, which is not on the map, it said so and then went on about Gateshead Highway, without saying that this is another street. That is the failed check.</li>
            <li>Asked about John Dobson Street before 15:00, it told how deep the water gets if the street floods, but not that this too held only before 15:00. No check caught it, because the fact itself was worded that way. The facts and the checker have been changed since. The answer above is the first one.</li>
          </ul></>}
      </Section>
    </div>
  )
}
