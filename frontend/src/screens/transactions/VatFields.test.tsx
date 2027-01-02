import { fireEvent, screen, waitFor } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import type { Schema } from '../../api/types.ts'
import {
  balances,
  categories,
  freelance,
  invoice,
  transaction,
  vatCategory,
} from '../../test/answers.ts'
import { answer, refuse } from '../../test/fakeApi.ts'
import { renderApp } from '../../test/renderApp.tsx'
import { AddTransaction } from './AddTransaction.tsx'
import { TransactionDialog } from './TransactionDialog.tsx'
import { vatInside } from './useVat.ts'

const URL = '/api/v1/transactions/{transaction_id}'
const UNPAID = '/api/v1/transactions/unpaid-vat'
const names = {
  categories: [...categories, freelance, vatCategory],
  accounts: balances.accounts,
}
const payment = { ...transaction, amount: -14999, booking_date: '2026-12-15' }
const later = {
  ...invoice,
  id: '00000000-0000-4000-8000-000000000024',
  description: 'Invoice 8',
  booking_date: '2026-12-20',
}

function open(item: Schema<'TransactionItem'>) {
  const onClose = vi.fn()
  renderApp(
    <TransactionDialog transaction={item} names={names} onClose={onClose} />,
  )
  return onClose
}

const type = (label: string, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } })
const tick = (label: RegExp) => fireEvent.click(screen.getByLabelText(label))
const click = (name: string) =>
  fireEvent.click(screen.getByRole('button', { name }))

test('calculates the VAT inside an amount', () => {
  expect(vatInside(12400)).toBe(2400)
  expect(vatInside(86138)).toBe(16672)
})

test('adds the VAT of freelance income', async () => {
  const requests = answer('patch', URL, invoice)
  const onClose = open({ ...invoice, vat: null })
  expect(screen.queryByLabelText('VAT, in €')).not.toBeInTheDocument()

  tick(/^Includes VAT/)
  expect(screen.getByLabelText('VAT, in €')).toHaveValue('240')
  click('Save')

  await waitFor(() => expect(onClose).toHaveBeenCalled())
  expect(await requests[0].json()).toEqual({ vat_amount: 24000 })
})

test('corrects and removes the VAT', async () => {
  const requests = answer('patch', URL, invoice)
  const onClose = open(invoice)

  type('VAT, in €', 'much')
  click('Save')
  expect(requests).toHaveLength(0)
  type('VAT, in €', '150.50')
  click('Save')
  await waitFor(() => expect(onClose).toHaveBeenCalledTimes(1))
  expect(await requests[0].json()).toEqual({ vat_amount: 15050 })

  tick(/^Includes VAT/)
  click('Save')
  await waitFor(() => expect(onClose).toHaveBeenCalledTimes(2))
  expect(await requests[1].json()).toEqual({ vat_amount: null })
})

test('says what was paid', () => {
  open({
    ...invoice,
    vat: { amount: 24000, payment_id: payment.id, paid_amount: 14999 },
  })

  expect(screen.getByText(/You paid 149.99\s€ of it/)).toBeInTheDocument()
})

test('asks only where there can be VAT', () => {
  open({ ...invoice, vat: null })
  expect(screen.getByLabelText(/^Includes VAT/)).toBeInTheDocument()

  tick(/^Transfer/)
  expect(screen.queryByLabelText(/^Includes VAT/)).not.toBeInTheDocument()
  tick(/^Transfer/)
  type('Category', categories[2].id)
  expect(screen.queryByLabelText(/^Includes VAT/)).not.toBeInTheDocument()
})

test('a payment covers the invoices before it', async () => {
  answer('get', UNPAID, [later, invoice])
  const requests = answer('patch', URL, payment)
  const onClose = open(payment)

  type('Category', vatCategory.id)
  // Too early, because the invoices aren't there yet.
  click('Save')
  expect(await screen.findByLabelText(/^Invoice 7/)).toBeChecked()
  expect(requests).toHaveLength(0)
  expect(screen.getByLabelText(/^Invoice 8/)).not.toBeChecked()
  expect(
    screen.getByText(/149.99\s€ counts .* 240.00\s€ is planned/),
  ).toBeInTheDocument()
  expect(screen.queryByLabelText(/^Remember/)).not.toBeInTheDocument()

  tick(/^Invoice 8/)
  click('Save')
  await waitFor(() => expect(onClose).toHaveBeenCalled())
  expect(await requests[0].json()).toEqual({
    category_id: vatCategory.id,
    pays_vat_of: [invoice.id, later.id],
  })
})

test('a saved payment keeps its invoices', async () => {
  answer('get', UNPAID, [invoice])
  const requests = answer('patch', URL, payment)
  const onClose = open({
    ...payment,
    category_id: vatCategory.id,
    pays_vat_of: [invoice.id],
  })
  expect(await screen.findByLabelText(/^Invoice 7/)).toBeChecked()

  click('Save')
  expect(onClose).toHaveBeenCalled()
  tick(/^Invoice 7/)
  expect(screen.getByText(/an expense of its own/)).toBeInTheDocument()
  click('Save')

  await waitFor(() => expect(onClose).toHaveBeenCalledTimes(2))
  expect(await requests[0].json()).toEqual({ pays_vat_of: [] })
})

test('says when there is nothing to pay', async () => {
  answer('get', UNPAID, [])
  open(payment)
  type('Category', vatCategory.id)
  expect(await screen.findByText(/^No invoice has/)).toBeInTheDocument()
})

test('says when the invoices did not load', async () => {
  refuse('get', UNPAID, 404, 'It failed.')
  open(payment)
  type('Category', vatCategory.id)
  expect(await screen.findByRole('alert')).toHaveTextContent('It failed.')
})

test('calculates again while an amount is typed', async () => {
  const requests = answer('post', '/api/v1/transactions', invoice)
  const onClose = vi.fn()
  renderApp(<AddTransaction names={names} onClose={onClose} />)

  click('Money in')
  type('Amount, in €', '12.40')
  type('Category', freelance.id)
  tick(/^Includes VAT/)
  expect(screen.getByLabelText('VAT, in €')).toHaveValue('2.40')
  type('Amount, in €', '124')
  expect(screen.getByLabelText('VAT, in €')).toHaveValue('24')
  click('Add')

  await waitFor(() => expect(onClose).toHaveBeenCalled())
  expect(await requests[0].json()).toMatchObject({ vat_amount: 2400 })
})
