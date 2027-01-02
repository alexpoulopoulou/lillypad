import { useMutation, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { api, load } from '../../api/client.ts'
import { groupsQuery, plannedVatQuery } from '../../api/queries.ts'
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
import { Notice } from '../../components/Notice.tsx'
import { Form } from '../../components/Form.tsx'
import { type Cents, formatEuro } from '../../format/money.ts'
import { scopes } from '../transactions/scopes.ts'
import {
  type BudgetMonth,
  budgetIn,
  isCopied,
  nameOfMonth,
  shiftMonth,
  vatIn,
} from './budgets.ts'
import styles from './CategoryDialog.module.css'
import { DeleteCategory } from './DeleteCategory.tsx'
import { sources, types } from './categoryTypes.ts'

type Input = Schema<'CategoryInput'>

type Values = {
  name: string
  type: Input['type']
  /** Expenses only. */
  group_id: string | null
  default_scope: Schema<'Scope'> | null
  /** `null` until it is clearly an amount. Expenses only. */
  monthly_budget: Cents | null
  /** The month that it is for. Variable expenses only. */
  budget_month: BudgetMonth
  /** The last two are for income only. */
  income_source: Schema<'IncomeSource'>
  is_taxable: boolean
}

type Props = {
  /** Leave it out to add a new one. */
  category?: Schema<'CategoryItem'>
  /** What a new one starts with. */
  initialType?: Input['type']
  /** The group that a new one starts in. */
  initialGroup?: Schema<'CategoryGroupItem'>
  /** The running month. */
  month: BudgetMonth
  onClose: () => void
}

export function CategoryDialog({
  category,
  initialType = 'variable',
  initialGroup,
  month,
  onClose,
}: Props) {
  const budgets = category?.budgets ?? []
  const group = category ? category.group : initialGroup
  // Until they are here, the one that it has is the only choice.
  const { data: groups = group ? [group] : [] } = useQuery(groupsQuery)
  const isVat = category?.is_vat ?? false
  const { data: vat } = useQuery({ ...plannedVatQuery, enabled: isVat })
  const [values, setValues] = useState<Values>({
    name: category?.name ?? '',
    type: category?.type ?? initialType,
    group_id: group?.id ?? null,
    default_scope: category?.default_scope ?? null,
    // A new one needs no plan yet.
    monthly_budget: category ? budgetIn(budgets, month) : 0,
    budget_month: month,
    income_source: category?.income_source ?? 'employer',
    is_taxable: category?.is_taxable ?? false,
  })
  const save = useMutation({
    mutationFn: (body: Input) =>
      category
        ? load(
            api.PUT('/api/v1/categories/{category_id}', {
              params: { path: { category_id: category.id } },
              body,
            }),
          )
        : load(api.POST('/api/v1/categories', { body })),
    onSuccess: onClose,
  })
  const [deleting, setDeleting] = useState(false)
  const errors = fieldErrors(save.error)
  const isIncome = values.type === 'income'
  const changesPast =
    category !== undefined &&
    (values.type !== category.type ||
      (isIncome && values.is_taxable !== category.is_taxable))
  const choices = Array.from({ length: 25 }, (_, index) =>
    shiftMonth(month, index - 12),
  )
  const isVariable = values.type === 'variable'
  const saved = budgetIn(budgets, month)
  const changesFixed =
    values.type === 'fixed' &&
    values.monthly_budget !== null &&
    saved !== null &&
    values.monthly_budget !== saved
  const change = (changes: Partial<Values>) =>
    setValues({ ...values, ...changes })

  // A month shows its own amount. What is typed for a new category stays.
  const chooseMonth = (next: BudgetMonth): Partial<Values> => ({
    budget_month: next,
    ...(category &&
      next !== values.budget_month && {
        monthly_budget: budgetIn(budgets, next),
      }),
  })

  const submit = () => {
    const {
      group_id,
      monthly_budget,
      budget_month,
      income_source,
      is_taxable,
      ...shared
    } = values
    if (isIncome) {
      save.mutate({ ...shared, income_source, is_taxable })
    } else if (monthly_budget !== null) {
      save.mutate({
        ...shared,
        group_id,
        monthly_budget,
        ...(isVariable && { budget_month }),
        is_taxable: false,
      })
    }
    // Else the field already says that the text isn't an amount.
  }

  if (category && deleting) {
    return (
      <DeleteCategory
        category={category}
        onCancel={() => setDeleting(false)}
        onDeleted={onClose}
      />
    )
  }

  return (
    <Dialog
      title={category ? 'Change category' : 'Add category'}
      onClose={onClose}
    >
      <Form
        onSubmit={submit}
        error={save.error}
        actions={
          <>
            <Button type="submit" busy={save.isPending}>
              Save
            </Button>
            {category && (
              <Button look="quiet" onClick={() => setDeleting(true)}>
                Delete
              </Button>
            )}
          </>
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
            if (!type) return
            // Only a variable one has a month to choose.
            change({ type: type.value, ...chooseMonth(month) })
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
          <>
            <SelectField
              label="Group"
              value={values.group_id ?? ''}
              onChange={(id) => change({ group_id: id || null })}
              error={errors.group_id}
              options={[
                { value: '', label: 'None' },
                ...groups.map(({ id, name }) => ({ value: id, label: name })),
              ]}
            />
            {isVariable && (
              <SelectField
                label="Month"
                value={values.budget_month}
                onChange={(next) => change(chooseMonth(next))}
                error={errors.budget_month}
                options={choices.map((value) => ({
                  value,
                  label: nameOfMonth(value) + (value === month ? ' (now)' : ''),
                }))}
              />
            )}
            <div>
              <AmountField
                // Another month starts with its own amount.
                key={category && values.budget_month}
                label={
                  isVariable
                    ? 'Budget for this month, in €'
                    : 'Budget for every month, in €'
                }
                required
                initial={values.monthly_budget ?? undefined}
                onChange={(monthly_budget) => change({ monthly_budget })}
                error={errors.monthly_budget}
              />
              {isVat && category && vat && (
                <p className={styles.hint}>
                  Your invoices of {nameOfMonth(values.budget_month)} add{' '}
                  {formatEuro(vatIn(vat, category.id, values.budget_month))} of
                  VAT to this, so it can stay at 0 €.
                </p>
              )}
              {isVariable && !isVat && (
                <p className={styles.hint}>
                  {isCopied(budgets, values.budget_month) &&
                    `Same as ${nameOfMonth(shiftMonth(values.budget_month, -1))} so far. `}
                  {values.budget_month < month
                    ? 'A change here is only for this month.'
                    : 'Later months start with the same amount, and you can change each one.'}
                </p>
              )}
            </div>
          </>
        )}
        {changesFixed && (
          <Notice>
            The new budget counts from this month on. Earlier months keep the
            one they had.
          </Notice>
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
        {changesPast && (
          <Notice>
            This also changes the figures of the past, because they are always
            worked out again.
          </Notice>
        )}
      </Form>
    </Dialog>
  )
}
