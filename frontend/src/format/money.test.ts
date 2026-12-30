import { expect, test } from 'vitest'
import { formatCompact, formatEuro, formatShare } from './money.ts'

test.each([
  [0, '0 €'],
  [5, '0,05 €'],
  [527000, '5.270 €'],
  [527050, '5.270,50 €'],
  [-527050, '-5.270,50 €'],
  [99999, '999,99 €'],
  [123456789000, '1.234.567.890 €'],
])('formats %i cents as %s', (cents, text) => {
  expect(formatEuro(cents)).toBe(text.replace(' ', '\u00a0'))
})

test('can always show cents and leave out the symbol', () => {
  expect(formatEuro(-1200, { alwaysShowCents: true, symbol: false })).toBe(
    '-12,00',
  )
})

test('refuses a fraction of a cent', () => {
  expect(() => formatEuro(0.5)).toThrow(RangeError)
})

test.each([
  [0, '0'],
  [-20, '0'],
  [85000, '850'],
  [-85000, '-850'],
  [99949, '999'],
  [99950, '1k'],
  [512000, '5,1k'],
  [994999, '9,9k'],
  [995000, '10k'],
  [1234500, '12k'],
  [123450000, '1.235k'],
])('shortens %i cents to %s', (cents, text) => {
  expect(formatCompact(cents)).toBe(text)
})

test.each([
  [0, '0%'],
  [0.004, '<1%'],
  [0.456, '46%'],
  [1, '100%'],
  [-0.2, '-20%'],
])('formats the share %d as %s', (share, text) => {
  expect(formatShare(share)).toBe(text)
})
