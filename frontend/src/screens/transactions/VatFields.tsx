import { AmountField } from '../../components/AmountField.tsx'
import { CheckboxField } from '../../components/Fields.tsx'
import { formatDay } from '../../format/dates.ts'
import { type Cents, formatEuro } from '../../format/money.ts'
import { describe } from './names.ts'
import type { Vat } from './useVat.ts'
import styles from './VatFields.module.css'

type Props = { vat: Vat; amount: Cents | null; error?: string }

/** Asks about VAT, but only where there can be any. */
export function VatFields({ vat, amount, error }: Props) {
  if (amount === null) return null
  if (vat.isIncome) return <Included vat={vat} amount={amount} error={error} />
  if (vat.isPayment) return <Invoices vat={vat} amount={amount} />
  return null
}

function Included({ vat, amount, error }: Props) {
  const paid = vat.saved?.paid_amount ?? null
  return (
    <>
      <CheckboxField
        label="Includes VAT (24%)"
        value={vat.isIncluded}
        onChange={vat.setIsIncluded}
        hint="The VAT is planned in the budget, in the month of this income. It counts as an expense once you record what you paid."
      />
      {vat.isIncluded && (
        <AmountField
          // Another amount has other VAT, so the field starts again.
          key={amount}
          label="VAT, in €"
          initial={vat.vatAmount ?? undefined}
          onChange={vat.setVatAmount}
          error={error}
          required
        />
      )}
      {vat.isIncluded && paid !== null && (
        <p className={styles.note}>
          You paid {exact(paid)} of it, and only that counts as an expense.
        </p>
      )}
    </>
  )
}

function Invoices({ vat, amount }: { vat: Vat; amount: Cents }) {
  const { data, error } = vat.invoices
  if (error) {
    return (
      <p role="alert" className={styles.error}>
        {error.message}
      </p>
    )
  }
  if (!data) return <p className={styles.note}>Loading the invoices…</p>
  const covered = data.filter(({ id }) => vat.pays.includes(id))
  const sum = covered.reduce((sum, item) => sum + (item.vat?.amount ?? 0), 0)
  return (
    <fieldset className={styles.invoices}>
      <legend>Pays the VAT of</legend>
      {data.map((item) => (
        <CheckboxField
          key={item.id}
          label={`${describe(item)[0]}, ${formatDay(item.booking_date)}: ${exact(item.vat?.amount ?? 0)}`}
          value={vat.pays.includes(item.id)}
          onChange={() => vat.toggle(item.id)}
        />
      ))}
      <p className={styles.note}>
        {covered.length > 0
          ? `${exact(-amount)} counts as an expense in the months of these invoices, where ${exact(sum)} is planned.`
          : data.length > 0
            ? 'Without an invoice, this payment is an expense of its own.'
            : 'No invoice has unpaid VAT, so this payment is an expense of its own.'}
      </p>
    </fieldset>
  )
}

function exact(cents: Cents): string {
  return formatEuro(cents, { alwaysShowCents: true })
}
