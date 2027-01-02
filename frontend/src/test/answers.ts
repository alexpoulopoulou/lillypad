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
        group: null,
        planned: 5000,
        actual: 6000,
        remaining: -1000,
        has_spending: true,
      },
      {
        category_id: '00000000-0000-4000-8000-000000000002',
        name: 'Rent',
        group: null,
        planned: 70000,
        actual: 82000,
        remaining: -12000,
        has_spending: true,
      },
      {
        category_id: '00000000-0000-4000-8000-000000000003',
        name: 'Travel',
        group: null,
        planned: 20000,
        actual: 0,
        remaining: 20000,
        has_spending: false,
      },
      {
        category_id: null,
        name: null,
        group: null,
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

/** Tracking began in October, and today is in December. */
export const insights: Schema<'Insights'> = {
  period: overview.period,
  cash_flow: months.map((month) =>
    month.number < 10
      ? { month, income: 0, expenses: 0, net: 0 }
      : { month, income: 150000, expenses: 100000, net: 50000 },
  ),
  wealth: months.slice(9).map((month, index) => ({
    month,
    net: 50000,
    total: 50000 * (index + 1),
  })),
  runway: {
    months: 5.46,
    month_count: 2,
    average_expenses: 100000,
    total_balance: 546000,
  },
  spending: {
    fixed: {
      total: 75000,
      largest: [
        {
          category_id: '00000000-0000-4000-8000-000000000002',
          name: 'Rent',
          amount: 70000,
        },
      ],
    },
    variable: {
      total: 25000,
      largest: [
        {
          category_id: '00000000-0000-4000-8000-000000000001',
          name: 'Books',
          amount: 15000,
        },
        {
          category_id: '00000000-0000-4000-8000-000000000003',
          name: 'Travel',
          amount: 10000,
        },
      ],
    },
    uncategorised: { total: 0, largest: [] },
  },
  changes: {
    month: months[11],
    is_running: true,
    month_count: 2,
    categories: [
      {
        category_id: '00000000-0000-4000-8000-000000000003',
        name: 'Travel',
        amount: 10000,
        usual: 30000,
        difference: -20000,
      },
      {
        category_id: '00000000-0000-4000-8000-000000000001',
        name: 'Books',
        amount: 15000,
        usual: 5000,
        difference: 10000,
      },
    ],
  },
}

/** One healthy account, and one that was never synced. */
export const balances: Schema<'BalancesOverview'> = {
  total: 500000,
  tax: { set_aside: 120050, vat: 0, yours_to_use: 379950 },
  cash: 3750,
  accounts: [
    {
      account_id: '00000000-0000-4000-8000-000000000011',
      name: 'Daily',
      bank: 'Test Bank',
      scope: 'private',
      balance: 500000,
      share: 1,
      change: 25000,
      last_synced_at: '2026-12-20T10:05:00Z',
      last_sync_error: null,
      consent: { status: 'healthy', valid_until: '2027-06-01T10:00:00Z' },
      last_payments: [
        {
          id: '00000000-0000-4000-8000-000000000031',
          booking_date: '2026-12-18',
          amount: -1250,
          description: 'Card payment',
          counterparty: 'Corner Shop',
        },
        {
          id: '00000000-0000-4000-8000-000000000032',
          booking_date: '2026-12-15',
          amount: -4000,
          description: '',
          counterparty: 'Bakery',
        },
      ],
    },
    {
      account_id: '00000000-0000-4000-8000-000000000012',
      name: 'Studio',
      bank: 'Other Bank',
      scope: 'business',
      balance: null,
      share: null,
      change: null,
      last_synced_at: null,
      last_sync_error: null,
      consent: { status: 'healthy', valid_until: '2027-06-01T10:00:00Z' },
      last_payments: [],
    },
  ],
  history: months.map((month) => ({
    month,
    amount:
      month.number < 11
        ? null
        : { total: 500000, business: 200000, private: 300000 },
  })),
}

export const categories: Schema<'CategoryItem'>[] = [
  {
    id: '00000000-0000-4000-8000-000000000001',
    name: 'Books',
    type: 'variable',
    group: null,
    default_scope: null,
    budgets: [{ month: '2026-11-01', amount: 5000 }],
    is_taxable: false,
    income_source: null,
    is_vat: false,
  },
  {
    id: '00000000-0000-4000-8000-000000000002',
    name: 'Rent',
    type: 'fixed',
    group: null,
    default_scope: 'private',
    budgets: [{ month: '2026-11-01', amount: 70000 }],
    is_taxable: false,
    income_source: null,
    is_vat: false,
  },
  {
    id: '00000000-0000-4000-8000-000000000004',
    name: 'Salary',
    type: 'income',
    group: null,
    default_scope: null,
    budgets: [],
    is_taxable: true,
    income_source: 'employer',
    is_vat: false,
  },
]

/** An expense with a category, from a bank. */
export const transaction: Schema<'TransactionItem'> = {
  id: '00000000-0000-4000-8000-000000000021',
  booking_date: '2026-12-10',
  amount: -1250,
  currency: 'EUR',
  description: 'Card payment',
  counterparty: 'Corner Bookshop',
  account_id: '00000000-0000-4000-8000-000000000011',
  category_id: '00000000-0000-4000-8000-000000000001',
  scope: 'private',
  note: null,
  is_transfer: false,
  is_cash: false,
  is_tax_payment: false,
  is_manual: false,
  vat: null,
  pays_vat_of: [],
}

export const transactions: Schema<'TransactionPage'> = {
  items: [transaction],
  total: 1,
}

export const rule: Schema<'RuleItem'> = {
  id: '00000000-0000-4000-8000-000000000031',
  field: 'counterparty',
  pattern: 'Corner Bookshop',
  category_id: '00000000-0000-4000-8000-000000000001',
  scope: null,
}

/** What it says after one more transaction got the category of the rule. */
export const memory: Schema<'RuleMemory'> & { undo: Schema<'RuleUndo'> } = {
  rule,
  undo: {
    rule_id: rule.id,
    previous: null,
    transactions: [
      {
        transaction_id: '00000000-0000-4000-8000-000000000022',
        scope: 'private',
      },
    ],
  },
}

export const freelance: Schema<'CategoryItem'> = {
  ...categories[2],
  id: '00000000-0000-4000-8000-000000000005',
  name: 'Projects',
  income_source: 'freelance',
}

export const vatCategory: Schema<'CategoryItem'> = {
  ...categories[0],
  id: '00000000-0000-4000-8000-000000000006',
  name: 'VAT',
  is_vat: true,
}

/** Freelance income with VAT that is not paid yet. */
export const invoice: Schema<'TransactionItem'> = {
  ...transaction,
  id: '00000000-0000-4000-8000-000000000023',
  amount: 124000,
  description: 'Invoice 7',
  category_id: freelance.id,
  vat: { amount: 24000, payment_id: null, paid_amount: null },
}
