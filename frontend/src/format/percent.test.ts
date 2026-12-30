import { expect, test } from 'vitest'
import { formatPercent, parsePercent } from './percent.ts'

test.each([
  ['22', 2200],
  ['22.5', 2250],
  ['0.07', 7],
  ['0', 0],
  ['100', 10000],
  [' 5 % ', 500],
])('reads "%s"', (text, points) => {
  expect(parsePercent(text)).toBe(points)
})

test.each(['', '22,5', '100.01', '-1', '1.234', 'a'])(
  'refuses "%s"',
  (text) => {
    expect(parsePercent(text)).toBeNull()
  },
)

test.each([
  [2200, '22'],
  [2250, '22.5'],
  [7, '0.07'],
])('writes %i', (points, text) => {
  expect(formatPercent(points)).toBe(text)
  expect(parsePercent(text)).toBe(points)
})
