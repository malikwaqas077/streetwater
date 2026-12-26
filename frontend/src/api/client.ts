export type Fact = { id: string; kind: string; text: string; place: string | null; to?: string; n?: number; many?: number; limit?: number; key?: boolean; via?: string[] }
export type Shown = { text: string; fact: string | null; by: 'model' | 'rules' | 'fact' | 'added'; stopped?: string; wrong?: string[] }
export type Advice = { id: string; text: string; title: string; url: string; rule?: boolean; topic?: string }
export type Route = { which: 'shortest' | 'careful'; line: [number, number][]; km: number; minutes: number; n: number; many: number; trouble: string[] }
export type Step = { tool: string; input: Record<string, string | number | null>; facts: string[]; error: string | null }
export type Said = { text: string; fact: string | null; wrong: string[] }
export type Answer = { sentences: Shown[]; advice: Advice[]; facts: Fact[]; routes: Route[]; trace: Step[]; engine: 'model' | 'rules'; why: string | null; first: Said[] | null; tokens: { calls: number; read: number; cached: number; written: number } | null; log: { n: number; hash: string }; left: number }
export type Place = { name: string; kind?: string; x: number; y: number }
export type People = 'resident' | 'wheelchair' | 'operator' | 'responder'
export type Start = { forecasts: { key: string; name: string; many: number }[]; width: number; height: number; times: string[]; limits: number[]; people: Record<People, string>; streets: Place[]; sites: Place[]; model: { ready: boolean; left: number; a_day: number } }
export type PlaceInfo = { name: string; facts: Fact[]; wet: number[]; deep: number[]; many: number }
export type Bin = { said: number; came: number; n: number }
export type Warn = { streets: number; flooded: number; spread: number[]; bins: Bin[]; fooled: Bin[]; cost: { ratio: number; always: number; never: number; one: number; many: number }[]; table: { at: number; warned: number; right: number; missed: number }[] }
export type Asked = { model: string; day: string; questions: { question: string; people: People; engine: string; first: number; stopped: number; reasons: string[]; checks: { name: string; ok: boolean }[]; seconds: number; calls: number; sentences: string[] }[] }
export type Results = {
  past: { spots: { name: string; x: number; y: number; seen: number | null; model: number }[]; anywhere: number }
  warnings: Record<string, Warn>
  checker: { true: number; held: number; bent: { how: string; n: number; slipped: number }[]; rounds: { first: { stopped: number; false: number; through: number; true: number }; now: { stopped: number; through: number }; slipped: string[] }[] }
  asked: Asked | null
}
export type LogRow = { n: number; at: string; forecast: string; people: string; engine: string; why: string | null; tools: string[]; facts: number; shown: number; stopped: number; added: number; advice: string[]; before: string; hash: string }

async function get<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(`./api/${path}`, init)
  if (!r.ok) throw new Error(r.status === 422 ? 'That could not be read. Please shorten or change it.' : `The server answered ${r.status}. Please try again.`)
  return r.json()
}
const post = <T,>(path: string, body: unknown) => get<T>(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
export const api = {
  start: () => get<Start>('start'),
  place: (name: string, key: string) => get<PlaceInfo>(`place?name=${encodeURIComponent(name)}&forecast_key=${key}`),
  near: (x: number, y: number) => get<{ name: string }>(`near?x=${x.toFixed(1)}&y=${y.toFixed(1)}`),
  ask: (b: { question: string; people: People; forecast: string; history: { question: string; answer: string }[]; model: boolean }) => post<Answer>('ask', b),
  bench: (key: string) => get<{ facts: Fact[]; spare: string[] }>(`bench?forecast_key=${key}`),
  check: (b: { text: string; fact: string; forecast: string }) => post<Said>('check', b),
  results: () => get<Results>('results'),
  log: () => get<{ rows: LogRow[]; count: number; broken: number | null }>('log'),
  guidance: () => get<Advice[]>('guidance'),
}
