import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'
import { api, load } from '../../api/client.ts'
import type { Schema } from '../../api/types.ts'
import { Button } from '../../components/Button.tsx'
import { TextField } from '../../components/Fields.tsx'
import { Form } from '../../components/Form.tsx'
import { Notice } from '../../components/Notice.tsx'
import { formatPercent, parsePercent } from '../../format/percent.ts'

type Settings = Schema<'SettingValues'>
type Name = keyof Settings

const percentError = 'Type a percentage from 0 to 100, such as 22.5.'

const fields: {
  name: Name
  label: string
  parse: (text: string) => number | null
  error: string
}[] = [
  {
    name: 'income_tax_rate_bp',
    label: 'Income tax, in % of taxable income',
    parse: parsePercent,
    error: percentError,
  },
  {
    name: 'tax_prepayment_rate_bp',
    label: 'Tax prepayment, in % of the income tax',
    parse: parsePercent,
    error: percentError,
  },
  {
    name: 'runway_months',
    label: 'Months that Runway looks back',
    parse: (text) => parseWhole(text, 60),
    error: 'Type a whole number from 1 to 60.',
  },
  {
    name: 'month_start_day',
    label: 'Day on which a month starts',
    parse: (text) => parseWhole(text, 28),
    error: 'Type a day from 1 to 28. Every month has these.',
  },
]

// The number of months only changes one average, which has no past.
const changePast: Name[] = [
  'income_tax_rate_bp',
  'tax_prepayment_rate_bp',
  'month_start_day',
]

function parseWhole(text: string, highest: number): number | null {
  const value = /^\d{1,2}$/.test(text.trim()) ? Number(text) : 0
  return value >= 1 && value <= highest ? value : null
}

/** The settings behind the figures. They are saved together. */
export function FiguresForm({ settings }: { settings: Settings }) {
  const [texts, setTexts] = useState<Record<Name, string>>({
    income_tax_rate_bp: formatPercent(settings.income_tax_rate_bp),
    tax_prepayment_rate_bp: formatPercent(settings.tax_prepayment_rate_bp),
    runway_months: String(settings.runway_months),
    month_start_day: String(settings.month_start_day),
  })
  const [showsErrors, setShowsErrors] = useState(false)
  const save = useMutation({
    mutationFn: (body: Settings) => load(api.PUT('/api/v1/settings', { body })),
  })

  const values = Object.fromEntries(
    fields.map(({ name, parse }) => [name, parse(texts[name])]),
  ) as Record<Name, number | null>
  const changesPast = changePast.some(
    (name) => values[name] !== null && values[name] !== settings[name],
  )

  const submit = () => {
    const isValid = Object.values(values).every((value) => value !== null)
    setShowsErrors(!isValid)
    if (isValid) save.mutate(values as Settings)
  }

  return (
    <Form
      onSubmit={submit}
      error={save.error}
      actions={
        <Button type="submit" busy={save.isPending}>
          Save
        </Button>
      }
    >
      {fields.map(({ name, label, error }) => (
        <TextField
          key={name}
          label={label}
          autoComplete="off"
          value={texts[name]}
          onChange={(text) => {
            setTexts({ ...texts, [name]: text })
            save.reset()
          }}
          error={showsErrors && values[name] === null ? error : undefined}
        />
      ))}
      {changesPast && !save.isSuccess && (
        <Notice>
          New tax rates and a new start day also change the figures of the past,
          because they are always worked out again.
        </Notice>
      )}
      {save.isSuccess && <Notice>Saved.</Notice>}
    </Form>
  )
}
