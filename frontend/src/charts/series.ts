import type { Month } from '../format/dates.ts'
import type { Cents } from '../format/money.ts'

/** One kind of amount in a chart. */
export type Series<Id extends string> = {
  id: Id
  label: string
  /** A CSS value, such as `var(--chart-fixed)`. */
  color: string
}

/** A month with an amount for each kind. `null` stands for no data. */
export type MonthAmounts<Id extends string> = { month: Month } & Record<
  Id,
  Cents | null
>
