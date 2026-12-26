// Take one screenshot of each page. Run from frontend/: node ../scripts/screenshots.mjs <base-url> <folder> [width]
import { mkdirSync } from 'node:fs'
import { createRequire } from 'node:module'
const { chromium } = createRequire(process.cwd() + '/')('@playwright/test')
const [base, dir, width = '1440'] = process.argv.slice(2)
mkdirSync(dir, { recursive: true })
const b = await chromium.launch({ executablePath: process.env.PW_CHROME, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] })
const p = await b.newPage({ viewport: { width: +width, height: 900 } })
p.on('console', (m) => m.type() === 'error' && console.log('console:', m.text()))
p.on('pageerror', (e) => console.log('error:', e.message))
for (const n of ['ask', 'fool', 'past', 'warn', 'tests', 'limits']) {
  await p.goto(`${base}#/${n}`)
  await p.getByRole('heading', { level: 1 }).waitFor()
  await p.waitForTimeout(6000)
  await p.screenshot({ path: `${dir}/${n}.png`, fullPage: true })
}
await b.close()
