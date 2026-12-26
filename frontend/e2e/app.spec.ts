import AxeBuilder from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

const PAGES = ['ask', 'fool', 'past', 'warn', 'tests', 'limits']
const open = async (page: Page, p: string) => { await page.goto(`./#/${p}`); await expect(page.getByRole('heading', { level: 1 })).toBeVisible() }
/** The tests never use the language model: it costs money and answers differently each time. */
const ask = async (page: Page, q: string) => {
  await page.getByLabel('Answer without the language model').check()
  await page.getByLabel('Your question').fill(q)
  await page.getByRole('button', { name: 'Ask', exact: true }).click()
}

test('a question about a street gets a chance, a time and the official advice', async ({ page }) => {
  await open(page, 'ask')
  await ask(page, 'Will Newgate Street flood?')
  const a = page.getByRole('article')
  await expect(a).toContainText('Newgate Street')
  await expect(a).toContainText(/of the 32|of 32|all 32/)
  await expect(a.getByRole('region', { name: 'Official advice' })).toContainText('Do not walk, cycle or drive through flood water.')
  await a.getByRole('button', { name: /show the fact/ }).first().click()
  await expect(a.getByText('The fact in the forecast:').first()).toBeVisible()
  await a.getByText('How this answer was made').click()
  await expect(a.getByText(/The question itself is not kept/)).toBeVisible()
})

test('a wheelchair user gets a wheelchair route, drawn on the map', async ({ page }) => {
  await open(page, 'ask')
  await page.getByRole('button', { name: 'Wheelchair user or carer' }).click()
  await ask(page, 'How do I get from Newcastle Medical Centre to Haymarket station at 15:30?')
  await expect(page.getByRole('article')).toContainText('wheelchair route from Newcastle Medical Centre to Haymarket station, leaving at 15:30')
  expect(await page.locator('svg[role=img] path').count()).toBeGreaterThanOrEqual(2)
})

test('a question it cannot answer gets no made-up answer', async ({ page }) => {
  await open(page, 'ask')
  await ask(page, 'Who will win the football?')
  await expect(page.getByRole('article')).toContainText('Please ask about a street or a place in Newcastle by name.')
})

test('a click on the map writes the question', async ({ page }) => {
  await open(page, 'ask')
  await page.locator('svg[role=img]').click({ position: { x: 380, y: 330 } })
  await expect(page.getByLabel('Your question')).toHaveValue(/How likely is .+ to flood, and when\?/)
})

test('the map moves with the clock', async ({ page }) => {
  await open(page, 'ask')
  await page.getByLabel('Time').fill('10')
  await expect(page.getByText('At 15:50')).toBeVisible()
  await page.getByRole('button', { name: 'Play the afternoon' }).click()
  await expect(page.getByText(/At 1[67]:\d0/)).toBeVisible()
  await page.getByRole('button', { name: 'Pause' }).click()
})

test('the checker stops a false sentence and lets the plain one through', async ({ page }) => {
  await open(page, 'fool')
  await page.getByRole('button', { name: 'Say it is safe' }).click()
  await expect(page.getByText(/^Stopped:.*only official advice may say what is safe/)).toBeVisible()
  await page.getByRole('button', { name: 'The plain truth' }).click()
  await expect(page.getByText('Let through.')).toBeVisible()
  await page.getByLabel('Your sentence').fill('Everything is probably fine.')
  await page.getByRole('button', { name: 'Check it' }).click()
  await expect(page.getByText(/^Stopped:/)).toHaveCount(2)
})

test('the choice of cost changes what is cheapest', async ({ page }) => {
  await open(page, 'warn')
  await page.getByRole('button', { name: '30%', exact: true }).click()
  await expect(page.getByText('Warn when the chance is 30% or more')).toBeVisible()
})

for (const p of PAGES) {
  test(`${p}: no accessibility faults, and it fits a phone`, async ({ page }) => {
    const faults: string[] = []
    page.on('pageerror', (e) => faults.push(e.message))
    await open(page, p)
    if (p === 'ask') { await ask(page, 'Will Newgate Street flood?'); await expect(page.getByRole('article')).toBeVisible() }
    await page.waitForTimeout(1000)
    expect((await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa']).analyze()).violations.map((v) => `${v.id}: ${v.nodes[0].html.slice(0, 160)}`)).toEqual([])
    await page.setViewportSize({ width: 390, height: 844 })
    await page.waitForTimeout(500)
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
    expect(faults).toEqual([])
  })
}
