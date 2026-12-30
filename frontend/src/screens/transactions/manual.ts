import type { Day } from '../../format/dates.ts'
import type { Cents } from '../../format/money.ts'

/** What somebody types for a transaction that no bank reports. */
export type ManualValues = {
  booking_date: Day
  /** Asked for instead of a sign, which is easy to forget. */
  direction: 'out' | 'in'
  /** `null` until it is clearly an amount. */
  amount: Cents | null
  description: string
  counterparty: string
}

/** The amount with its sign: below zero if the money went out. */
export function toSigned(
  amount: Cents,
  direction: ManualValues['direction'],
): Cents {
  return direction === 'out' ? -amount : amount
}
