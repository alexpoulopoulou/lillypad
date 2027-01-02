import { expect, test } from 'vitest'
import {
  budgetIn,
  isCopied,
  monthOf,
  nameOfMonth,
  shiftMonth,
} from './budgets.ts'

test('a month starts on the chosen day', () => {
  expect(monthOf('2027-01-09', 10)).toBe('2026-12-01')
  expect(monthOf('2027-01-10', 10)).toBe('2027-01-01')
  expect(monthOf('2027-01-01', 1)).toBe('2027-01-01')
})

test('shifts and names a month', () => {
  expect(shiftMonth('2026-12-01', 1)).toBe('2027-01-01')
  expect(shiftMonth('2026-12-01', -12)).toBe('2025-12-01')
  expect(nameOfMonth('2026-12-01')).toBe('December 2026')
})

test('a budget counts until the next one', () => {
  const budgets = [
    { month: '2026-11-01', amount: 100 },
    { month: '2027-01-01', amount: 300 },
  ]
  const months = ['2026-10-01', '2026-11-01', '2026-12-01', '2027-02-01']

  expect(months.map((month) => budgetIn(budgets, month))).toEqual([
    100, 100, 100, 300,
  ])
  // The first one isn't a copy of an earlier month.
  expect(months.map((month) => isCopied(budgets, month))).toEqual([
    false,
    false,
    true,
    true,
  ])
  expect(budgetIn([], '2026-10-01')).toBeNull()
})
