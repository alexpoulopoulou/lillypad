import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'
import { api, load } from '../../api/client.ts'
import { fieldErrors } from '../../api/errors.ts'
import type { Schema } from '../../api/types.ts'
import { AmountField } from '../../components/AmountField.tsx'
import { Button } from '../../components/Button.tsx'
import { Dialog } from '../../components/Dialog.tsx'
import {
  CheckboxField,
  SelectField,
  TextField,
} from '../../components/Fields.tsx'
import { Form } from '../../components/Form.tsx'
import type { Cents } from '../../format/money.ts'
import { scopes } from '../transactions/scopes.ts'
import { sources, types } from './categoryTypes.ts'

type Input = Schema<'CategoryInput'>

type Values = {
  name: string
  type: Input['type']
  default_scope: Schema<'Scope'> | null
  /** `null` until it is clearly an amount. Expenses only. */
  monthly_budget: Cents | null
  /** The last two are for income only. */
  income_source: Schema<'IncomeSource'>
  is_taxable: boolean
}

type Props = { onClose: () => void }

export function CategoryDialog({ onClose }: Props) {
  const [values, setValues] = useState<Values>({
    name: '',
    type: 'variable',
    default_scope: null,
    monthly_budget: null,
    income_source: 'employer',
    is_taxable: false,
  })
  const save = useMutation({
    mutationFn: (body: Input) => load(api.POST('/api/v1/categories', { body })),
    onSuccess: onClose,
  })
  const errors = fieldErrors(save.error)
  const isIncome = values.type === 'income'
  const change = (changes: Partial<Values>) =>
    setValues({ ...values, ...changes })

  const submit = () => {
    const { monthly_budget, income_source, is_taxable, ...shared } = values
    if (isIncome) {
      save.mutate({ ...shared, income_source, is_taxable })
    } else if (monthly_budget !== null) {
      save.mutate({ ...shared, monthly_budget, is_taxable: false })
    }
    // Else the field already says that the text isn't an amount.
  }

  return (
    <Dialog title="Add category" onClose={onClose}>
      <Form
        onSubmit={submit}
        error={save.error}
        actions={
          <Button type="submit" busy={save.isPending}>
            Save
          </Button>
        }
      >
        <TextField
          label="Name"
          required
          value={values.name}
          onChange={(name) => change({ name })}
          error={errors.name}
        />
        <SelectField
          label="Type"
          value={values.type}
          onChange={(value) => {
            const type = types.find((option) => option.value === value)
            if (type) change({ type: type.value })
          }}
          error={errors.type}
          options={types}
        />
        {isIncome ? (
          <>
            <SelectField
              label="Source"
              value={values.income_source}
              onChange={(value) => {
                const source = sources.find((option) => option.value === value)
                if (source) change({ income_source: source.value })
              }}
              error={errors.income_source}
              options={sources}
            />
            <CheckboxField
              label="Taxable"
              value={values.is_taxable}
              onChange={(is_taxable) => change({ is_taxable })}
              error={errors.is_taxable}
              hint="A part of this income is set aside for tax."
            />
          </>
        ) : (
          <AmountField
            label="Budget for a month, in €"
            required
            initial={values.monthly_budget ?? undefined}
            onChange={(monthly_budget) => change({ monthly_budget })}
            error={errors.monthly_budget}
          />
        )}
        <SelectField
          label="Scope of its transactions"
          value={values.default_scope ?? ''}
          onChange={(value) =>
            change({
              default_scope:
                scopes.find((option) => option.value === value)?.value ?? null,
            })
          }
          error={errors.default_scope}
          options={[{ value: '', label: 'Same as the account' }, ...scopes]}
        />
      </Form>
    </Dialog>
  )
}
