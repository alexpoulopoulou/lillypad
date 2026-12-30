import type { Schema } from '../api/types.ts'
import { makeMonths } from './months.ts'

// Made-up answers of the API. The amounts are in cents.

export const settings: Schema<'SettingValues'> = {
  income_tax_rate_bp: 1000,
  tax_prepayment_rate_bp: 5000,
  runway_months: 3,
  month_start_day: 1,
}

const months = makeMonths(12).map((month) => ({
  ...month,
  first_day: `2026-${String(month.number).padStart(2, '0')}-01`,
  last_day: `2026-${String(month.number).padStart(2, '0')}-28`,
}))

export const overview: Schema<'Overview'> = {
  period: {
    first_day: '2026-12-01',
    last_day: '2026-12-31',
    is_one_month: true,
  },
  savings: { total: 80000, business: 100000, private: -20000 },
  savings_before_tax: { total: 110050, business: 130050, private: -20000 },
  expenses: { total: 90000, business: 10000, private: 80000 },
  budget: {
    categories: [
      {
        category_id: '00000000-0000-4000-8000-000000000001',
        name: 'Books',
        planned: 5000,
        actual: 6000,
        remaining: -1000,
        has_spending: true,
      },
      {
        category_id: '00000000-0000-4000-8000-000000000002',
        name: 'Rent',
        planned: 70000,
        actual: 82000,
        remaining: -12000,
        has_spending: true,
      },
      {
        category_id: '00000000-0000-4000-8000-000000000003',
        name: 'Travel',
        planned: 20000,
        actual: 0,
        remaining: 20000,
        has_spending: false,
      },
      {
        category_id: null,
        name: null,
        planned: 0,
        actual: 2000,
        remaining: -2000,
        has_spending: true,
      },
    ],
    total: { planned: 95000, actual: 90000, remaining: 5000 },
  },
  income_by_month: months.map((month) => ({
    month,
    employer: 100000,
    freelance: 50000,
    other: 7000,
  })),
  expenses_by_month: months.map((month) => ({
    month,
    fixed: 70000,
    variable: 18000,
    uncategorised: 2000,
  })),
}
