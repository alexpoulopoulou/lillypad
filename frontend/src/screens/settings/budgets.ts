import type { Schema } from '../../api/types.ts'
import { type Day, formatLongMonth } from '../../format/dates.ts'
import type { Cents } from '../../format/money.ts'

/**
 * The first day of a calendar month, which stands for the month that is named
 * after it. That one can start on a later day.
 */
export type BudgetMonth = Day

type Budgets = readonly Schema<'BudgetItem'>[]

/** The month that a day belongs to, when months start on `startDay`. */
export function monthOf(day: Day, startDay: number): BudgetMonth {
  const month: BudgetMonth = `${day.slice(0, 7)}-01`
  return Number(day.slice(8)) < startDay ? shiftMonth(month, -1) : month
}

export function shiftMonth(month: BudgetMonth, count: number): BudgetMonth {
  const [year, number] = month.split('-').map(Number)
  return new Date(Date.UTC(year, number - 1 + count)).toISOString().slice(0, 10)
}

/** `December 2026` */
export function nameOfMonth(month: BudgetMonth): string {
  const [year, number] = month.split('-').map(Number)
  return formatLongMonth({ year, number })
}

/**
 * What is planned for a month. Without a budget of its own, it has the one of
 * the month before. `null` for income.
 */
export function budgetIn(budgets: Budgets, month: BudgetMonth): Cents | null {
  const last = budgets.findLast((budget) => budget.month <= month)
  return (last ?? budgets.at(0))?.amount ?? null
}

/** Tells if the amount of a month is only the one of the month before. */
export function isCopied(budgets: Budgets, month: BudgetMonth): boolean {
  return (
    budgets.some((budget) => budget.month < month) &&
    !budgets.some((budget) => budget.month === month)
  )
}

/** The VAT of the invoices of a month, which is planned on top of the budget. */
export function vatIn(
  planned: readonly Schema<'PlannedVat'>[],
  categoryId: string,
  month: BudgetMonth,
): Cents {
  const found = planned.find(
    (item) => item.category_id === categoryId && item.month === month,
  )
  return found?.amount ?? 0
}
