import type { Schema } from '../api/types.ts'

// Made-up answers of the API. The amounts are in cents.

export const settings: Schema<'SettingValues'> = {
  income_tax_rate_bp: 1000,
  tax_prepayment_rate_bp: 5000,
  runway_months: 3,
  month_start_day: 1,
}
