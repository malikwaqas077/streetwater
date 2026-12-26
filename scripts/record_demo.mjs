// Record the captioned walkthrough from the running app (Playwright stills joined with ffmpeg).
// Run from frontend/: PW_CHROME=/usr/bin/google-chrome node ../scripts/record_demo.mjs <base-url> <out.mp4>
import { execFileSync } from 'node:child_process'
import { mkdirSync, rmSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { dirname, join, resolve } from 'node:path'
const { chromium } = createRequire(process.cwd() + '/')('@playwright/test')

const base = process.argv[2] ?? 'http://127.0.0.1:8522/streetwater/'
const out = resolve(process.argv[3] ?? 'StreetWater_Demo_Waqas_Ahmad.mp4')
const tmp = join(dirname(out), '_video_tmp')
rmSync(tmp, { recursive: true, force: true })
mkdirSync(tmp, { recursive: true })

const CAP = `([kind, title, sub]) => {
  let el = document.getElementById('cr-cap');
  if (!el) { el = document.createElement('div'); el.id = 'cr-cap'; document.body.appendChild(el); }
  if (kind === 'none') { el.style.display = 'none'; return; }
  if (kind === 'card') {
    el.style.cssText = 'display:flex;position:fixed;inset:0;z-index:99999;background:linear-gradient(135deg,#101c33,#1b3157 60%,#1f5ea8);color:#fff;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:60px;font-family:Inter Variable,Inter,sans-serif';
    el.innerHTML = '<div style="font-family:Bricolage Grotesque Variable,sans-serif;font-size:56px;font-weight:700;margin-bottom:22px">' + title + '</div><div style="font-size:25px;line-height:1.5;max-width:1150px;opacity:.94">' + sub + '</div>';
  } else {
    el.style.cssText = 'display:block;position:fixed;left:50%;bottom:22px;transform:translateX(-50%);z-index:99999;width:1180px;background:rgba(16,28,51,.96);color:#fff;padding:16px 26px;border-radius:14px;font-family:Inter Variable,Inter,sans-serif;box-shadow:0 10px 30px rgba(0,0,0,.35)';
    el.innerHTML = '<div style="font-size:17px;font-weight:600;color:#ffd21f;margin-bottom:6px">' + title + '</div><div style="font-size:21px;line-height:1.45">' + sub + '</div>';
  }
}`

const browser = await chromium.launch({ executablePath: process.env.PW_CHROME, args: ['--lang=en-GB'], env: { ...process.env, LANGUAGE: 'en_GB', LANG: 'en_GB.UTF-8' } })
const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1.5, locale: 'en-GB' })
const frames = []
async function snap(kind, title, sub, hold) {
  await page.evaluate(`(${CAP})(${JSON.stringify([kind, title, sub])})`)
  await page.waitForTimeout(500)
  const p = join(tmp, `f${String(frames.length).padStart(3, '0')}.png`)
  await page.screenshot({ path: p })
  await page.evaluate(`(${CAP})(["none"])`)
  frames.push([p, hold])
}
const scrollTo = async (y) => { await page.evaluate((v) => window.scrollTo(0, v), y); await page.waitForTimeout(700) }

const see = async (loc, y = 90) => { await loc.evaluate((e, o) => window.scrollTo(0, e.getBoundingClientRect().top + window.scrollY - o), y); await page.waitForTimeout(700) }

const go = async (hash) => { await page.goto(base + hash); await page.waitForTimeout(900); await page.evaluate(() => window.scrollTo(0, 0)) }
const R = await (await page.request.get(base + 'api/results')).json()
const ask = async (who, q, model) => {
  await go('#/ask'); await page.reload(); await page.getByRole('button', { name: who }).click()
  await page.getByLabel('Answer without the language model').setChecked(!model)
  await page.getByLabel('Your question').fill(q); await page.getByRole('button', { name: 'Ask', exact: true }).click()
  await page.getByRole('article').waitFor({ timeout: 90000 }); await page.waitForTimeout(1200)
}

await go('#/ask')
await snap('card', 'StreetWater', 'Ask a flood forecast in plain words. Every sentence is checked against the forecast before you see it.<br><br><span style="font-size:21px">A self-initiated demo by <b>Waqas Ahmad</b> for the Loughborough University post REQ260925<br>It replays storms like the one of 28 June 2012 in Newcastle. It is not a forecast of today.</span>', 8)
await go('#/ask')
await snap('bar', 'One storm, 32 versions', 'A water model runs the same afternoon with different rain. The map shows in how many versions each street floods.', 8)
await page.getByRole('button', { name: 'Play the afternoon' }).click()
await page.evaluate(`(${CAP})(${JSON.stringify(['bar', 'The clock moves, the water follows', 'Ten minutes at a time, on 19,043 stretches of street.'])})`)
for (let i = 0; i < 14; i++) { const p = join(tmp, `f${String(frames.length).padStart(3, '0')}.png`); await page.screenshot({ path: p }); frames.push([p, 0.5]); await page.waitForTimeout(350) }
await page.evaluate(`(${CAP})(["none"])`)
await ask('At home or out', 'I have stock in a basement on Percy Street. What should I do?', true)
await snap('bar', 'A shop owner asks', 'The language model picks the tools and writes. Code checks each sentence. The advice is official, word for word.', 11)
await page.getByRole('article').getByRole('button', { name: /show the fact/ }).first().click(); await page.waitForTimeout(500)
await snap('bar', 'Every sentence opens to its fact', 'One place, one depth, one number of versions. If they do not match, the sentence is stopped.', 8)
await ask('Wheelchair user or carer', 'I use a wheelchair. How do I get from Newcastle Medical Centre to Haymarket station at 15:30?', true)
await snap('bar', 'The same forecast, for a wheelchair user', 'The route has no steps and no steep slopes. If the model leaves out a serious fact, a rule adds it.', 11)
await go('#/fool'); await page.getByRole('button', { name: 'Say it is safe' }).click(); await page.getByText(/^Stopped:/).first().waitFor()
await see(page.getByRole('heading', { name: /Your sentence about it/ }), 60)
await snap('bar', 'Try to fool the checker', 'It has no language model in it. It knows the places, the numbers and a short list of words for each kind of fact.', 9)
await go('#/tests')
const c = R.checker, r3 = c.rounds.at(-1)
await snap('bar', `New misleading sentences: ${r3.first.stopped} of ${r3.first.false} stopped at the first try`, 'Each round was written before the checker saw it. What got through is shown as well.', 10)
await see(page.getByRole('heading', { name: 'The assistant itself' }), 60)
await snap('bar', 'The real model, with the checks written first', 'Each question, what was stopped, and which checks failed.', 8)
await go('#/past')
await snap('bar', 'Does the water model match 2012?', 'Four reported spots, next to what the model gives. One is good, one is not, and the page says so.', 10)
await go('#/warn'); await page.getByRole('button', { name: '30%', exact: true }).click(); await page.waitForTimeout(500)
await snap('bar', 'At what chance should you warn?', 'It depends on what a false alarm costs. Choose the share, and the page shows the cheapest rule.', 9)
await go('#/limits')
await snap('bar', 'What it does not show', 'A simple water model, one city, and no test yet with real people. That study would come first.', 9)
await snap('card', 'github.com/malikwaqas077/streetwater', 'Python, C, FastAPI, React, a language model with tool calling<br>Checks written before the runs, pytest, Playwright, Docker, CI<br><br><span style="font-size:21px">Live: waqas-thinkcentre-m91p.tail92ae0.ts.net/streetwater<br>Contains Environment Agency and gov.uk data (OGL v3). Streets © OpenStreetMap contributors<br><br>Waqas Ahmad</span>', 6)
await browser.close()

const list = frames.map(([p, d]) => `file '${p}'\nduration ${d}`).join('\n') + `\nfile '${frames.at(-1)[0]}'\n`
writeFileSync(join(tmp, 'list.txt'), list)
execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', join(tmp, 'list.txt'),
  '-vf', 'scale=1920:1200:flags=lanczos,format=yuv420p', '-r', '25', '-c:v', 'libx264', '-crf', '20', '-movflags', '+faststart', out])
rmSync(tmp, { recursive: true, force: true })
console.log('wrote', out, frames.reduce((a, [, d]) => a + d, 0), 's')
