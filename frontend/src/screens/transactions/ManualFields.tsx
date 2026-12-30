import { AmountField } from '../../components/AmountField.tsx'
import { DateField, TextField } from '../../components/Fields.tsx'
import { ChoiceButtons } from '../../components/FilterButtons.tsx'
import type { ManualValues } from './manual.ts'

type Props = {
  values: ManualValues
  onChange: (changes: Partial<ManualValues>) => void
  errors: Readonly<Partial<Record<string, string>>>
}

const directions = [
  { id: 'out', label: 'Money out' },
  { id: 'in', label: 'Money in' },
] as const

/** The fields that only a manual transaction can change. */
export function ManualFields({ values, onChange, errors }: Props) {
  return (
    <>
      <ChoiceButtons
        label="Direction"
        options={directions}
        value={values.direction}
        onChange={(direction) => onChange({ direction })}
      />
      <AmountField
        label="Amount, in €"
        required
        initial={values.amount ?? undefined}
        onChange={(amount) => onChange({ amount })}
        error={errors.amount}
      />
      <DateField
        label="Date"
        required
        value={values.booking_date}
        onChange={(booking_date) => onChange({ booking_date })}
        error={errors.booking_date}
      />
      <TextField
        label="Description"
        value={values.description}
        onChange={(description) => onChange({ description })}
        error={errors.description}
      />
      <TextField
        label="Paid to or received from"
        value={values.counterparty}
        onChange={(counterparty) => onChange({ counterparty })}
        error={errors.counterparty}
      />
    </>
  )
}
