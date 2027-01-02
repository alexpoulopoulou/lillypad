import type { Schema } from '../../api/types.ts'
import { formatDay } from '../../format/dates.ts'
import { formatEuro } from '../../format/money.ts'
import { accountOf, categoryOf, describe, type Names } from './names.ts'
import styles from './TransactionRow.module.css'

type Props = { transaction: Schema<'TransactionItem'>; names: Names }

/** One transaction: a card on a phone, and a row with columns elsewhere. */
export function TransactionRow({ transaction, names }: Props) {
  const { amount, is_transfer, is_tax_payment, is_manual, vat } = transaction
  const [main, rest] = describe(transaction)
  const marks = [
    is_transfer && describeTransfer(transaction),
    is_tax_payment && 'Tax payment',
    vat && describeVat(vat),
    is_manual && 'Added by hand',
  ].filter((mark) => typeof mark === 'string')
  const hasCategory = transaction.category_id !== null
  // These two don't need a category, so there is nothing to say without one.
  const needsCategory = !is_transfer && !is_tax_payment

  return (
    <span className={styles.row}>
      <span className={styles.text}>
        <span className={styles.main}>{main}</span>{' '}
        {rest && <span className={styles.muted}>{rest}</span>}{' '}
        {marks.length > 0 && (
          <span className={styles.marks}>
            {marks.map((mark) => (
              <span key={mark} className={styles.mark}>
                {mark}
              </span>
            ))}
          </span>
        )}
      </span>
      <span className={`${styles.amount} ${amount > 0 ? styles.income : ''}`}>
        {amount > 0 && '+'}
        {formatEuro(amount, { alwaysShowCents: true })}
      </span>
      <span className={styles.details}>
        <span className={styles.date}>
          {formatDay(transaction.booking_date)}
        </span>
        <span className={styles.place}>
          <span className={hasCategory ? undefined : styles.missing}>
            {(hasCategory || needsCategory) && categoryOf(transaction, names)}
          </span>
          <span>{accountOf(transaction, names)}</span>
        </span>
      </span>
    </span>
  )
}

function describeVat({ amount, paid_amount }: Schema<'VatInfo'>): string {
  const counted = formatEuro(paid_amount ?? amount, { alwaysShowCents: true })
  return `VAT ${counted}${paid_amount === null ? '' : ' paid'}`
}

function describeTransfer({
  is_cash,
  amount,
}: Schema<'TransactionItem'>): string {
  if (!is_cash) return 'Transfer'
  return amount < 0 ? 'Cash withdrawal' : 'Cash deposit'
}
