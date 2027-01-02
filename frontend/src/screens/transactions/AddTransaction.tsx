import { categoryOptions } from '../../categories/groups.ts'
import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'
import { api, load } from '../../api/client.ts'
import { fieldErrors } from '../../api/errors.ts'
import type { Schema } from '../../api/types.ts'
import { Button } from '../../components/Button.tsx'
import { Dialog } from '../../components/Dialog.tsx'
import { SelectField } from '../../components/Fields.tsx'
import { Form } from '../../components/Form.tsx'
import { getToday } from '../../format/dates.ts'
import { type ManualValues, toSigned } from './manual.ts'
import { ManualFields } from './ManualFields.tsx'
import styles from './AddTransaction.module.css'
import type { Names } from './names.ts'
import { scopes } from './scopes.ts'
import { useVat } from './useVat.ts'
import { VatFields } from './VatFields.tsx'

type Props = { names: Names; onClose: () => void }

/** For cash, or anything else that the bank doesn't report. */
export function AddTransaction({ names, onClose }: Props) {
  const [values, setValues] = useState<ManualValues>(() => ({
    booking_date: getToday(),
    direction: 'out',
    amount: null,
    description: '',
    counterparty: '',
  }))
  const [categoryId, setCategoryId] = useState('')
  const [accountId, setAccountId] = useState('')
  const [chosenScope, setScope] = useState('')
  const category = names.categories.find(({ id }) => id === categoryId)
  // Nothing else tells the scope of cash without a category, and most is private.
  const hasOwnScope = Boolean(accountId || category?.default_scope)
  const scope = chosenScope || (hasOwnScope ? '' : 'private')
  const amount =
    values.amount === null ? null : toSigned(values.amount, values.direction)
  const vat = useVat({
    booking_date: values.booking_date,
    amount,
    category,
    isOther: false,
  })
  const add = useMutation({
    mutationFn: (body: Schema<'NewTransaction'>) =>
      load(api.POST('/api/v1/transactions', { body })),
    onSuccess: onClose,
  })
  const errors = fieldErrors(add.error)

  const submit = () => {
    // The field already says that the text isn't an amount.
    if (amount === null || !vat.isReady) return
    // What isn't chosen isn't sent. Sending "no category" would mean that it
    // should never get one, also not from a rule.
    add.mutate({
      booking_date: values.booking_date,
      amount,
      description: values.description,
      counterparty: values.counterparty || undefined,
      category_id: categoryId || undefined,
      account_id: accountId || undefined,
      scope: scopes.find(({ value }) => value === scope)?.value,
      ...vat.changes,
    } as Schema<'NewTransaction'>)
  }

  return (
    <Dialog title="Add cash payment" onClose={onClose}>
      <Form
        onSubmit={submit}
        error={add.error}
        actions={
          <Button type="submit" busy={add.isPending}>
            Add
          </Button>
        }
      >
        <ManualFields
          values={values}
          onChange={(changes) => setValues({ ...values, ...changes })}
          errors={errors}
        />
        <SelectField
          label="Category"
          value={categoryId}
          onChange={setCategoryId}
          error={errors.category_id}
          options={[
            { value: '', label: 'None' },
            ...categoryOptions(names.categories),
          ]}
        />
        <VatFields vat={vat} amount={amount} error={errors.vat_amount} />
        <SelectField
          label="Account"
          value={accountId}
          onChange={setAccountId}
          error={errors.account_id}
          options={[
            { value: '', label: 'Cash' },
            ...names.accounts.map(({ account_id, name }) => ({
              value: account_id,
              label: name,
            })),
          ]}
        />
        <SelectField
          label="Scope"
          value={scope}
          onChange={setScope}
          error={errors.scope}
          options={[
            ...(hasOwnScope
              ? [{ value: '', label: 'Same as the category or the account' }]
              : []),
            ...scopes,
          ]}
        />
        {!accountId && values.direction === 'out' && (
          <p className={styles.hint}>
            Cash from an ATM is not an expense. It counts as spent when you add
            here what you paid for.
          </p>
        )}
      </Form>
    </Dialog>
  )
}
