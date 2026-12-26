import { expect, test } from 'vitest'
import { chancePaint, step } from './water'
test('shares fall in the right step', () => {
  expect([0, 0.03, 0.2, 0.39, 0.4, 0.8, 1].map(step)).toEqual([-1, 0, 1, 1, 2, 4, 4])
})
test('no water has no colour, some water always has', () => {
  expect(chancePaint(32)(0)[3]).toBe(0)
  expect(chancePaint(32)(1)[3]).toBeGreaterThan(0)
})
