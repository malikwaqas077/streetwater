import { useQuery } from '@tanstack/react-query'
import { api } from '../api/client'
import { Chip, ErrorBox, PageHead, Section, Spinner } from '../components/ui'

const LIMITS = [
  ['It is not a warning service.', 'The rain is made up around one real storm. Nothing here says anything about today.'],
  ['The flood model is simple.', '4 m cells, no pipes, one rate for all drains, no wind, tide or river level. It was compared with two reported depths, which is far too few.'],
  ['32 versions are not many.', 'They cannot tell 3% from 6%, so chances are given to the nearest 5%. How far the versions differ is my own choice, not taken from a weather service.'],
  ['Nobody has tested the words on people.', 'Whether “6 of 32 versions” is understood by the people who need it is a question for a study with them. That matters most for wheelchair users and carers, who I have not spoken to.'],
  ['The checker reads form, not meaning.', 'It can stop a true sentence and can let a clumsy one through. It cannot see whether the most important thing comes first.'],
  ['Routes know little about the pavement.', 'They leave out steps and avoid steep streets for a wheelchair. Kerbs, crossings, surfaces and works are not in the data.'],
  ['Only English, only text.', 'No speech, no large print setting, no other languages.'],
  ['Official advice can change.', 'The passages were copied from gov.uk on 26 December 2026. A real service would have to fetch them and have them approved.'],
]
export function LimitsPage() {
  const log = useQuery({ queryKey: ['log'], queryFn: api.log, staleTime: 0 }), g = useQuery({ queryKey: ['guidance'], queryFn: api.guidance })
  return (
    <div className="space-y-5">
      <PageHead title="What this cannot do">I built this to show how a language model could sit between a flood forecast and the public without adding anything of its own. These are the gaps between that and something people could rely on.</PageHead>
      <dl className="grid gap-x-8 gap-y-4 md:grid-cols-2 max-w-6xl">{LIMITS.map(([t, d]) => <div key={t}><dt className="font-semibold">{t}</dt><dd className="text-[15px] text-ink-soft">{d}</dd></div>)}</dl>
      <Section title="The log" note="One line for each answer. Each line holds the hash of the one before, so a change shows. Questions are not kept: they can say where somebody lives and who cannot walk.">
        {log.isPending ? <Spinner /> : log.error ? <ErrorBox error={log.error} /> : <>
          <p className="text-sm mb-2">{log.data!.broken ? <Chip tone="danger">Broken at line {log.data!.broken}</Chip> : <Chip tone="good">All {log.data!.count} lines fit together</Chip>}</p>
          <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Log"><table className="w-full"><thead><tr>{['Line', 'Time', 'Asked by', 'Answered by', 'Tools', 'Sentences', 'Stopped', 'Added', 'Hash'].map((h) => <th key={h} className="th">{h}</th>)}</tr></thead>
            <tbody>{log.data!.rows.slice(0, 12).map((x) => <tr key={x.n} className="border-t border-line"><td className="td">{x.n}</td><td className="td whitespace-nowrap">{x.at.slice(0, 16).replace('T', ' ')}</td><td className="td">{x.people}</td><td className="td">{x.engine}</td><td className="td">{x.tools.join(', ') || 'none'}</td><td className="td">{x.shown}</td><td className="td">{x.stopped}</td><td className="td">{x.added}</td><td className="td font-mono text-xs">{x.hash.slice(0, 10)}</td></tr>)}</tbody></table></div></>}
      </Section>
      <Section title="All the official advice the assistant can choose from" note="Copied word for word. Contains public sector information licensed under the Open Government Licence v3.0.">
        {g.data ? <ul className="space-y-2 text-sm">{g.data.map((x) => <li key={x.id}>“{x.text}” <a className="underline text-brand" href={x.url}>{x.title}</a></li>)}</ul> : <ErrorBox error={g.error} />}
      </Section>
    </div>
  )
}
