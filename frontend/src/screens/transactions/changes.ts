import type { Schema } from '../../api/types.ts'

/** VAT has its own rules. See `useVat`. */
type Change = Omit<Schema<'TransactionChange'>, 'vat_amount' | 'pays_vat_of'>

/**
 * Returns only the values that differ. The backend remembers every field that
 * it gets as set by hand, and then no sync or rule changes it again.
 */
export function findChanges(
  before: Schema<'TransactionItem'>,
  after: Change,
): Change {
  return Object.fromEntries(
    Object.entries(after).filter(
      ([name, value]) => value !== before[name as keyof Change],
    ),
  )
}
