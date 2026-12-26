import clsx from 'clsx'
import { Check, ChevronDown, Plus, ShieldX, TriangleAlert } from 'lucide-react'
import { useState } from 'react'
import type { Answer as A, Fact, Shown } from '../api/client'

const TOOL: Record<string, string> = { find_place: 'Looked up a name', look_at_place: 'Looked at a place', find_route: 'Worked out routes', sites_at_risk: 'Listed sites at risk', worst_streets: 'Listed the worst streets' }

function Line({ s, fact, lead }: { s: Shown; fact?: Fact; lead: boolean }) {
  const [open, setOpen] = useState(false)
  return (
    <li>
      <p className={clsx(lead ? 'text-base font-medium' : 'text-[15px]')}>
        {s.text}{' '}
        {fact && <button type="button" onClick={() => setOpen(!open)} aria-expanded={open} className={clsx('chip align-[1px] cursor-pointer focus-ring', s.by === 'added' || s.by === 'fact' ? 'bg-warn-soft text-warn' : 'bg-brand-soft text-brand')}>
          {s.by === 'added' ? <Plus size={11} aria-hidden /> : s.by === 'fact' ? <ShieldX size={11} aria-hidden /> : <Check size={11} aria-hidden />}{s.by === 'added' ? 'added by a rule' : s.by === 'fact' ? 'rewritten' : 'checked'}<span className="sr-only">, show the fact behind it</span>
        </button>}
      </p>
      {open && fact && (
        <div className="mt-1.5 mb-1 border-l-4 border-line pl-3 text-sm text-ink-soft space-y-1">
          <p>The fact in the forecast: “{fact.text}”</p>
          {s.by === 'added' && <p>The assistant left this out. A rule in the code puts it back, because it is about deep water or about the route asked for.</p>}
          {s.by === 'fact' && <p>The assistant wrote “{s.stopped}”. The checker stopped it ({s.wrong?.join('; ')}), so the fact is shown instead.</p>}
        </div>
      )}
    </li>
  )
}

export function AnswerCard({ a }: { a: A }) {
  const book = new Map(a.facts.map((f) => [f.id, f])), stopped = a.first?.filter((p) => p.wrong.length) ?? []
  return (
    <article aria-label="Answer" className="space-y-3">
      <ul className="space-y-2">{a.sentences.map((s, i) => <Line key={i} s={s} fact={s.fact ? book.get(s.fact) : undefined} lead={i === 0} />)}</ul>
      {a.routes.length > 0 && (
        <p className="flex flex-wrap gap-x-4 gap-y-1 text-sm text-ink-soft">
          {a.routes.map((r) => <span key={r.which} className="inline-flex items-center gap-1.5"><span aria-hidden className="w-6 border-t-4" style={{ borderColor: r.which === 'careful' ? '#146c43' : '#c2410c', borderStyle: r.which === 'careful' || a.routes.length === 1 ? 'solid' : 'dashed' }} />{r.which === 'careful' ? 'More careful' : 'Shortest'}: {r.km} km, {r.minutes} minutes, clear in {r.n} of {r.many}</span>)}
        </p>
      )}
      {a.advice.length > 0 && (
        <section aria-label="Official advice" className="rounded-lg bg-sign text-night px-4 py-3">
          <h3 className="font-semibold flex items-center gap-2"><TriangleAlert size={17} aria-hidden /> Official advice, word for word</h3>
          <ul className="mt-1.5 space-y-1.5 text-[15px]">
            {a.advice.map((g) => <li key={g.id}>“{g.text}” <a className="underline whitespace-nowrap" href={g.url} title={g.title}>gov.uk</a></li>)}
          </ul>
        </section>
      )}
      <details className="text-sm group">
        <summary className="cursor-pointer list-none inline-flex items-center gap-1 text-brand font-medium focus-ring rounded"><ChevronDown size={15} aria-hidden className="transition-transform group-open:rotate-180" /> How this answer was made</summary>
        <ol className="mt-2 space-y-1.5 text-ink-soft list-decimal pl-5">
          {a.engine === 'rules' && <li>The language model was not used ({a.why}). Simple rules read the question, and the sentences are the plain ones of the forecast.</li>}
          {a.trace.map((t, i) => <li key={i}>{TOOL[t.tool] ?? t.tool}: {Object.values(t.input).filter((v) => v !== null).join(', ')}. {t.error ? `Refused: ${t.error}` : t.facts.length ? `${t.facts.length} facts came back.` : ''}</li>)}
          {a.first && <li>The model wrote {a.first.length} sentences. The checker {stopped.length ? `stopped ${stopped.length} of them and asked for the answer again:` : 'let all of them through.'}
            {stopped.length > 0 && <ul className="list-disc pl-5 mt-1">{stopped.map((p, i) => <li key={i}>“{p.text}” ({p.wrong.join('; ')})</li>)}</ul>}</li>}
          <li>{a.advice.filter((g) => g.rule).length} of {a.advice.length} passages of advice are there because of a rule, not because the model chose them.</li>
          {a.tokens && <li>{a.tokens.calls} requests to the model, {(a.tokens.read + a.tokens.cached).toLocaleString('en-GB')} tokens read ({a.tokens.cached.toLocaleString('en-GB')} from the cache) and {a.tokens.written.toLocaleString('en-GB')} written.</li>}
          <li>Line {a.log.n} of the log, {a.log.hash}. The question itself is not kept.</li>
        </ol>
      </details>
    </article>
  )
}
