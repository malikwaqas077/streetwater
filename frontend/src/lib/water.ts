/** Shares of the forecast and their colours, light to dark. */
export const STEPS = [
  { from: 0.001, label: 'up to 20%', rgb: [166, 204, 240] }, { from: 0.2, label: '20 to 40%', rgb: [108, 167, 225] }, { from: 0.4, label: '40 to 60%', rgb: [59, 128, 201] },
  { from: 0.6, label: '60 to 80%', rgb: [28, 90, 163] }, { from: 0.8, label: '80% or more', rgb: [12, 53, 110] },
] as const
export function step(share: number) {
  let s = -1
  STEPS.forEach((x, i) => { if (share >= x.from) s = i })
  return s
}
export const css = (i: number) => `rgb(${STEPS[i].rgb.join(' ')})`

/** Reads one of the server's grey pictures and paints it. `paint` gives red, green, blue and alpha for a grey value. */
export async function tint(url: string, paint: (v: number) => readonly [number, number, number, number]): Promise<string> {
  const r = await fetch(url)
  if (!r.ok) throw new Error('The map could not be loaded.')
  const im = await createImageBitmap(await r.blob(), { colorSpaceConversion: 'none' })
  const c = document.createElement('canvas')
  c.width = im.width
  c.height = im.height
  const g = c.getContext('2d', { willReadFrequently: true })!
  g.drawImage(im, 0, 0)
  const d = g.getImageData(0, 0, c.width, c.height)
  const table = Array.from({ length: 256 }, (_, v) => paint(v))
  for (let i = 0; i < d.data.length; i += 4) d.data.set(table[d.data[i]], i)
  g.putImageData(d, 0, 0)
  return c.toDataURL()
}
export const chancePaint = (many: number) => (v: number) => {
  const s = step(v / many)
  return s < 0 ? ([0, 0, 0, 0] as const) : ([...STEPS[s].rgb, 225] as unknown as readonly [number, number, number, number])
}
