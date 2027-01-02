import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { unpaidVatQuery } from '../../api/queries.ts'
import type { Schema } from '../../api/types.ts'
import type { Day } from '../../format/dates.ts'
import type { Cents } from '../../format/money.ts'

const RATE = 24

/** The VAT inside an amount that includes it. */
export function vatInside(amount: Cents): Cents {
  return Math.round((amount * RATE) / (100 + RATE))
}

type Input = {
  /** The saved transaction. A new one has none. */
  transaction?: Schema<'TransactionItem'>
  booking_date: Day
  /** Below zero if the money goes out. `null` while it isn't clear. */
  amount: Cents | null
  category: Schema<'CategoryItem'> | undefined
  /** If it is a transfer or a tax payment, which have no VAT. */
  isOther: boolean
}

/**
 * What the form knows about VAT: if the income includes it, or which invoices
 * the expense pays it for.
 */
export function useVat(input: Input) {
  const { transaction, booking_date, amount, category, isOther } = input
  const saved = transaction?.vat ?? null
  const [isIncluded, setIsIncluded] = useState(saved !== null)
  // Without a typed amount, it is calculated.
  const [typed, setTyped] = useState<Cents | null | undefined>(saved?.amount)
  const [chosen, setChosen] = useState<readonly string[]>()

  const isIncome =
    !isOther &&
    amount !== null &&
    amount > 0 &&
    category?.income_source === 'freelance'
  const isPayment =
    !isOther && amount !== null && amount < 0 && category?.is_vat === true
  const invoices = useQuery({
    ...unpaidVatQuery(transaction?.id),
    enabled: isPayment,
  })

  const vatAmount = typed === undefined ? vatInside(amount ?? 0) : typed
  const wasPayment = transaction?.category_id === category?.id
  const before = transaction?.pays_vat_of ?? []
  const suggested = (invoices.data ?? [])
    .filter((item) => item.booking_date <= booking_date)
    .map(({ id }) => id)
  const pays = chosen ?? (wasPayment ? before : suggested)

  const changes: Pick<
    Schema<'TransactionChange'>,
    'vat_amount' | 'pays_vat_of'
  > = {}
  if (isIncome) {
    const after = isIncluded ? vatAmount : null
    if (after !== (saved?.amount ?? null)) changes.vat_amount = after
  }
  if (isPayment) {
    const isSame =
      pays.length === before.length && pays.every((id) => before.includes(id))
    if (!isSame) changes.pays_vat_of = [...pays]
  }

  return {
    isIncome,
    isPayment,
    saved,
    isIncluded,
    setIsIncluded,
    vatAmount,
    setVatAmount: setTyped,
    invoices,
    pays,
    toggle: (id: string) =>
      setChosen(
        pays.includes(id)
          ? pays.filter((other) => other !== id)
          : [...pays, id],
      ),
    /** What to send. */
    changes,
    /** If not, the VAT would count wrong, so the form can't be sent yet. */
    isReady:
      !(isIncome && isIncluded && vatAmount === null) &&
      !(isPayment && invoices.data === undefined),
  }
}

export type Vat = ReturnType<typeof useVat>
