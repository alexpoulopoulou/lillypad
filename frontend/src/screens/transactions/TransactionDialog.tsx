import { categoryOptions } from '../../categories/groups.ts'
import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'
import { api, load } from '../../api/client.ts'
import { fieldErrors } from '../../api/errors.ts'
import type { Schema } from '../../api/types.ts'
import { Button } from '../../components/Button.tsx'
import { ConfirmDelete } from '../../components/ConfirmDelete.tsx'
import { Dialog } from '../../components/Dialog.tsx'
import {
  CheckboxField,
  SelectField,
  TextField,
} from '../../components/Fields.tsx'
import { Form } from '../../components/Form.tsx'
import { formatDay } from '../../format/dates.ts'
import { formatEuro } from '../../format/money.ts'
import { useRemember } from '../../remember/useRemember.ts'
import { findChanges } from './changes.ts'
import { type ManualValues, toSigned } from './manual.ts'
import { ManualFields } from './ManualFields.tsx'
import { accountOf, categoryOf, describe, type Names } from './names.ts'
import { scopes } from './scopes.ts'
import styles from './TransactionDialog.module.css'
import { useVat } from './useVat.ts'
import { VatFields } from './VatFields.tsx'

const CASH_OUT = 'Taken out as cash'
const CASH_IN = 'Cash that you paid in'

type Props = {
  transaction: Schema<'TransactionItem'>
  names: Names
  /** A category that is already chosen, but not saved. */
  categoryId?: string
  onClose: () => void
}

/** Shows a transaction, and changes it. */
export function TransactionDialog({
  transaction,
  names,
  categoryId,
  onClose,
}: Props) {
  const [values, setValues] = useState({
    category_id: categoryId ?? transaction.category_id,
    scope: transaction.scope,
    note: transaction.note,
    is_transfer: transaction.is_transfer,
    is_cash: transaction.is_cash,
    is_tax_payment: transaction.is_tax_payment,
  })
  const [manual, setManual] = useState<ManualValues>({
    booking_date: transaction.booking_date,
    direction: transaction.amount < 0 ? 'out' : 'in',
    amount: Math.abs(transaction.amount),
    description: transaction.description,
    counterparty: transaction.counterparty ?? '',
  })
  const category = names.categories.find(({ id }) => id === values.category_id)
  const amount =
    manual.amount === null ? null : toSigned(manual.amount, manual.direction)
  const vat = useVat({
    transaction,
    booking_date: manual.booking_date,
    amount,
    category,
    isOther: values.is_transfer || values.is_tax_payment,
  })
  const remember = useRemember()
  const [remembers, setRemembers] = useState(true)
  // Only for a new choice, so a new note doesn't make a rule.
  const canRemember =
    values.category_id !== null &&
    values.category_id !== transaction.category_id &&
    // Each VAT payment is for other invoices, so a rule can't know them.
    !category?.is_vat &&
    !transaction.is_manual &&
    !values.is_transfer &&
    !values.is_tax_payment
  const save = useMutation({
    mutationFn: async (body: Schema<'TransactionChange'>) => {
      await load(
        api.PATCH('/api/v1/transactions/{transaction_id}', {
          params: { path: { transaction_id: transaction.id } },
          body,
        }),
      )
      if (canRemember && remembers) {
        await remember(transaction.id, categoryOf(values, names))
      }
    },
    onSuccess: onClose,
  })
  const [deleting, setDeleting] = useState(false)
  const errors = fieldErrors(save.error)
  const change = (changes: Partial<typeof values>) =>
    setValues({ ...values, ...changes })

  const submit = () => {
    // The field already says that the text isn't an amount.
    if (amount === null || !vat.isReady) return
    const { booking_date, description, counterparty } = manual
    const changes = {
      ...findChanges(transaction, {
        ...values,
        booking_date,
        description,
        amount,
        counterparty: counterparty || null,
      }),
      ...vat.changes,
    }
    if (Object.keys(changes).length > 0) save.mutate(changes)
    else onClose()
  }

  if (deleting) {
    return (
      <ConfirmDelete
        title="Delete this transaction?"
        remove={() =>
          load(
            api.DELETE('/api/v1/transactions/{transaction_id}', {
              params: { path: { transaction_id: transaction.id } },
            }),
          )
        }
        onCancel={() => setDeleting(false)}
        onDeleted={onClose}
      >
        <Summary transaction={transaction} names={names} />
      </ConfirmDelete>
    )
  }

  return (
    <Dialog title="Transaction" onClose={onClose}>
      <Summary transaction={transaction} names={names} />
      <Form
        onSubmit={submit}
        error={save.error}
        actions={
          <>
            <Button type="submit" busy={save.isPending}>
              Save
            </Button>
            {transaction.is_manual && (
              <Button look="quiet" onClick={() => setDeleting(true)}>
                Delete
              </Button>
            )}
          </>
        }
      >
        {transaction.is_manual && (
          <ManualFields
            values={manual}
            onChange={(changes) => setManual({ ...manual, ...changes })}
            errors={errors}
          />
        )}
        <SelectField
          label="Category"
          value={values.category_id ?? ''}
          onChange={(id) => change({ category_id: id || null })}
          error={errors.category_id}
          options={[
            { value: '', label: 'None' },
            ...categoryOptions(names.categories),
          ]}
        />
        <VatFields vat={vat} amount={amount} error={errors.vat_amount} />
        {canRemember && (
          <CheckboxField
            label="Remember for similar transactions"
            value={remembers}
            onChange={setRemembers}
          />
        )}
        <SelectField
          label="Scope"
          value={values.scope}
          onChange={(scope) =>
            change({ scope: scope === 'business' ? 'business' : 'private' })
          }
          error={errors.scope}
          options={scopes}
        />
        <TextField
          label="Note"
          value={values.note ?? ''}
          onChange={(note) => change({ note: note || null })}
          error={errors.note}
        />
        <CheckboxField
          label="Transfer"
          value={values.is_transfer}
          // Without the mark, it can't be cash either.
          onChange={(is_transfer) => change({ is_transfer, is_cash: false })}
          error={errors.is_transfer}
          hint="Between your own accounts, or cash from an ATM, so it is no income and no expense. When you remove this mark, the other side of the transfer can lose it too."
        />
        {values.is_transfer && transaction.account_id !== null && (
          <CheckboxField
            label={amount !== null && amount > 0 ? CASH_IN : CASH_OUT}
            value={values.is_cash}
            onChange={(is_cash) => change({ is_cash })}
            error={errors.is_cash}
            hint="Changes the cash that you have left, in Balances."
          />
        )}
        <CheckboxField
          label="Tax payment"
          value={values.is_tax_payment}
          onChange={(is_tax_payment) => change({ is_tax_payment })}
          error={errors.is_tax_payment}
          hint="Lowers what is set aside for tax. It counts in the cash flow, but not in the expenses or the budget."
        />
      </Form>
    </Dialog>
  )
}

function Summary({ transaction, names }: Omit<Props, 'onClose'>) {
  const [main, rest] = describe(transaction)
  return (
    <div className={styles.summary}>
      <div className={styles.text}>
        <p>
          <strong>{main}</strong>
        </p>
        {rest && <p>{rest}</p>}
        <p>
          {formatDay(transaction.booking_date)} ·{' '}
          {accountOf(transaction, names)}
        </p>
      </div>
      <p className={styles.amount}>
        {formatEuro(transaction.amount, { alwaysShowCents: true })}
      </p>
    </div>
  )
}
