import { useMutation, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { api, load } from '../../api/client.ts'
import { fieldErrors } from '../../api/errors.ts'
import { overridesQuery } from '../../api/queries.ts'
import type { Schema } from '../../api/types.ts'
import { AmountField } from '../../components/AmountField.tsx'
import { Button } from '../../components/Button.tsx'
import { Dialog } from '../../components/Dialog.tsx'
import { SelectField } from '../../components/Fields.tsx'
import { Form } from '../../components/Form.tsx'
import { Loaded } from '../../components/Loaded.tsx'
import {
  formatLongMonth,
  formatShortMonth,
  getToday,
} from '../../format/dates.ts'
import { type Cents, formatEuro } from '../../format/money.ts'
import listStyles from './List.module.css'
import styles from './MonthBudgets.module.css'

type Override = Schema<'BudgetOverrideItem'>
type Month = Pick<Override, 'year' | 'month'>

const PATH = '/api/v1/budget-overrides/{category_id}/{year}/{month}'

const nameOf = ({ year, month }: Month) =>
  formatLongMonth({ year, number: month })

type Props = { category: Schema<'CategoryItem'>; onClose: () => void }

/** The months in which a category has another budget than usual. */
export function MonthBudgets({ category, onClose }: Props) {
  const query = useQuery(overridesQuery)
  const [editing, setEditing] = useState<Override | null>(null)
  // A new form after each change starts empty again.
  const [formNumber, setFormNumber] = useState(0)
  const startForm = (override: Override | null) => {
    setEditing(override)
    setFormNumber(formNumber + 1)
  }
  const pathOf = ({ year, month }: Month) => ({
    params: { path: { category_id: category.id, year, month } },
  })
  const remove = useMutation({
    mutationFn: (month: Month) => load(api.DELETE(PATH, pathOf(month))),
    onSuccess: () => startForm(null),
  })
  const save = useMutation({
    mutationFn: ({ amount, ...month }: Month & { amount: Cents }) =>
      load(api.PUT(PATH, { ...pathOf(month), body: { amount } })),
    onSuccess: () => startForm(null),
  })

  return (
    <Dialog title={`${category.name}: single months`} onClose={onClose}>
      <p className={styles.usual}>
        Every other month has its usual budget
        {category.monthly_budget !== null &&
          `, which is ${formatEuro(category.monthly_budget)} now`}
        .
      </p>
      <Loaded query={query}>
        {(overrides) => (
          <ul className={`${listStyles.list} ${styles.months}`}>
            {overrides
              .filter(({ category_id }) => category_id === category.id)
              .map((override) => (
                <li key={nameOf(override)} className={listStyles.item}>
                  <span>
                    {nameOf(override)}: {formatEuro(override.amount)}
                  </span>
                  <span className={styles.buttons}>
                    <button
                      type="button"
                      aria-label={`Change ${nameOf(override)}`}
                      onClick={() => startForm(override)}
                    >
                      Change
                    </button>
                    <button
                      type="button"
                      aria-label={`Delete ${nameOf(override)}`}
                      onClick={() => {
                        if (!remove.isPending) remove.mutate(override)
                      }}
                    >
                      Delete
                    </button>
                  </span>
                </li>
              ))}
          </ul>
        )}
      </Loaded>
      <MonthForm
        key={formNumber}
        editing={editing}
        busy={save.isPending}
        error={save.error ?? remove.error}
        onSave={(values) => save.mutate(values)}
      />
    </Dialog>
  )
}

type FormProps = {
  editing: Override | null
  busy: boolean
  error: Error | null
  onSave: (values: Month & { amount: Cents }) => void
}

function MonthForm({ editing, busy, error, onSave }: FormProps) {
  const [thisYear, thisMonth] = getToday().split('-').map(Number)
  const [year, setYear] = useState(editing?.year ?? thisYear)
  const [month, setMonth] = useState(editing?.month ?? thisMonth)
  const [amount, setAmount] = useState(editing?.amount ?? null)
  const years = [-2, -1, 0, 1, 2].map((offset) => thisYear + offset)

  return (
    <Form
      onSubmit={() => {
        if (amount !== null) onSave({ year, month, amount })
      }}
      error={error}
      actions={
        <Button type="submit" busy={busy}>
          {editing ? 'Save month' : 'Add month'}
        </Button>
      }
    >
      <div className={styles.fields}>
        <SelectField
          label="Month"
          // Another month would be another budget, and not a change of this one.
          disabled={editing !== null}
          value={String(month)}
          onChange={(value) => setMonth(Number(value))}
          options={Array.from({ length: 12 }, (_, index) => ({
            value: String(index + 1),
            label: formatShortMonth({ year, number: index + 1 }),
          }))}
        />
        <SelectField
          label="Year"
          disabled={editing !== null}
          value={String(year)}
          onChange={(value) => setYear(Number(value))}
          options={[...new Set([...years, year])]
            .toSorted((a, b) => a - b)
            .map((value) => ({ value: String(value), label: String(value) }))}
        />
      </div>
      <AmountField
        label="Budget, in €"
        required
        initial={editing?.amount}
        onChange={setAmount}
        error={fieldErrors(error).amount}
      />
    </Form>
  )
}
