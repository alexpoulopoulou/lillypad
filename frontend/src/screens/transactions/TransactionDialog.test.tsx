import { cleanup, fireEvent, screen, waitFor } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import type { Schema } from '../../api/types.ts'
import {
  balances,
  categories,
  memory,
  transaction,
} from '../../test/answers.ts'
import { answer, refuse } from '../../test/fakeApi.ts'
import { renderApp } from '../../test/renderApp.tsx'
import { TransactionDialog } from './TransactionDialog.tsx'

const URL = '/api/v1/transactions/{transaction_id}'
const REMEMBER = '/api/v1/rules/remember'
const [, rent] = categories

function open(changes: Partial<Schema<'TransactionItem'>> = {}) {
  const onClose = vi.fn()
  renderApp(
    <TransactionDialog
      transaction={{ ...transaction, ...changes }}
      names={{ categories, accounts: balances.accounts }}
      onClose={onClose}
    />,
  )
  return onClose
}

const type = (label: string, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } })
const click = (name: string) =>
  fireEvent.click(screen.getByRole('button', { name }))

test('changes the category, and remembers it', async () => {
  const requests = answer('patch', URL, transaction)
  const remembered = answer('post', REMEMBER, memory)
  const onClose = open()
  expect(screen.queryByLabelText(/^Remember/)).not.toBeInTheDocument()
  expect(screen.getByLabelText('Category')).toHaveDisplayValue('Books')

  type('Category', rent.id)
  click('Save')

  await waitFor(() => expect(onClose).toHaveBeenCalled())
  expect(requests[0].url).toContain(transaction.id)
  expect(await requests[0].json()).toEqual({ category_id: rent.id })
  expect(await remembered[0].json()).toEqual({ transaction_id: transaction.id })
  expect(screen.getByRole('status')).toHaveTextContent('will always be Rent')
})

test('can change the category of one only', async () => {
  answer('patch', URL, transaction)
  const remembered = answer('post', REMEMBER, memory)
  const onClose = open()

  type('Category', rent.id)
  fireEvent.click(screen.getByLabelText(/^Remember/))
  click('Save')

  await waitFor(() => expect(onClose).toHaveBeenCalled())
  expect(remembered).toHaveLength(0)
})

test.each([
  { is_manual: true },
  { is_transfer: true },
  { is_tax_payment: true },
])('has nothing to remember for %o', (changes) => {
  open(changes)

  type('Category', rent.id)

  expect(screen.queryByLabelText(/^Remember/)).not.toBeInTheDocument()
})

test('removes the category', async () => {
  const requests = answer('patch', URL, transaction)
  const onClose = open()

  type('Category', '')
  click('Save')

  await waitFor(() => expect(onClose).toHaveBeenCalled())
  expect(await requests[0].json()).toEqual({ category_id: null })
})

test('keeps the choice when saving failed', async () => {
  refuse('patch', URL, 422, 'The category does not exist.')
  const onClose = open()

  type('Category', rent.id)
  click('Save')

  expect(await screen.findByRole('alert')).toHaveTextContent(
    'The category does not exist.',
  )
  expect(screen.getByLabelText('Category')).toHaveValue(rent.id)
  expect(onClose).not.toHaveBeenCalled()
})

test('sends nothing when nothing changed', () => {
  const onClose = open()

  click('Save')

  expect(onClose).toHaveBeenCalled()
})

test('sends only what changed', async () => {
  const requests = answer('patch', URL, transaction)
  const onClose = open({ note: 'Old' })

  type('Scope', 'business')
  type('Note', 'For work')
  click('Save')

  await waitFor(() => expect(onClose).toHaveBeenCalled())
  expect(await requests[0].json()).toEqual({
    scope: 'business',
    note: 'For work',
  })
})

test('removes the note', async () => {
  const requests = answer('patch', URL, transaction)
  const onClose = open({ note: 'Old' })

  type('Note', '')
  click('Save')

  await waitFor(() => expect(onClose).toHaveBeenCalled())
  expect(await requests[0].json()).toEqual({ note: null })
})

test.each([
  ['Transfer', 'is_transfer'],
  ['Tax payment', 'is_tax_payment'],
])('marks and unmarks: %s', async (label, name) => {
  const requests = answer('patch', URL, transaction)
  const onClose = open({ is_transfer: false, is_tax_payment: false })
  expect(screen.getByLabelText(label)).toHaveAccessibleDescription(/\w/)

  fireEvent.click(screen.getByLabelText(label))
  click('Save')

  await waitFor(() => expect(onClose).toHaveBeenCalled())
  expect(await requests[0].json()).toEqual({ [name]: true })

  cleanup()
  const onCloseAgain = open({ [name]: true })
  fireEvent.click(screen.getByLabelText(label))
  click('Save')

  await waitFor(() => expect(onCloseAgain).toHaveBeenCalled())
  expect(await requests[1].json()).toEqual({ [name]: false })
})

test('changes the data of a manual transaction', async () => {
  const requests = answer('patch', URL, transaction)
  const onClose = open({ is_manual: true })
  expect(screen.getByLabelText('Amount, in €')).toHaveValue('12.50')

  type('Amount, in €', '20')
  type('Paid to or received from', '')
  click('Save')

  await waitFor(() => expect(onClose).toHaveBeenCalled())
  expect(await requests[0].json()).toEqual({
    amount: -2000,
    counterparty: null,
  })
})

test('changes the direction of a manual transaction', async () => {
  const requests = answer('patch', URL, transaction)
  const onClose = open({ is_manual: true })

  click('Money in')
  click('Save')

  await waitFor(() => expect(onClose).toHaveBeenCalled())
  expect(await requests[0].json()).toEqual({ amount: 1250 })
})

test('has no fields for the data of a bank', () => {
  open()

  expect(screen.queryByLabelText('Amount, in €')).not.toBeInTheDocument()
  expect(screen.queryByLabelText('Date')).not.toBeInTheDocument()
})

test('deletes a manual transaction after asking', async () => {
  const requests = answer('delete', URL, undefined)
  const onClose = open({ is_manual: true })

  click('Delete')
  expect(screen.getByRole('dialog')).toHaveTextContent('Corner Bookshop')
  expect(requests).toHaveLength(0)
  click('Delete')

  await waitFor(() => expect(onClose).toHaveBeenCalled())
  expect(requests[0].url).toContain(transaction.id)
})

test('can still keep a manual transaction', () => {
  const onClose = open({ is_manual: true })

  type('Note', 'Typed before')
  click('Delete')
  click('Keep it')

  expect(screen.getByLabelText('Note')).toHaveValue('Typed before')
  expect(onClose).not.toHaveBeenCalled()
})

test('says when deleting failed', async () => {
  refuse('delete', URL, 404, 'The transaction does not exist.')
  open({ is_manual: true })

  click('Delete')
  click('Delete')

  expect(await screen.findByRole('alert')).toHaveTextContent('does not exist')
})

test('has no way to delete the data of a bank', () => {
  open()

  expect(
    screen.queryByRole('button', { name: 'Delete' }),
  ).not.toBeInTheDocument()
})

test('marks a transfer as cash', async () => {
  const requests = answer('patch', URL, transaction)
  const onClose = open()
  expect(screen.queryByLabelText('Taken out as cash')).not.toBeInTheDocument()

  fireEvent.click(screen.getByLabelText('Transfer'))
  fireEvent.click(screen.getByLabelText('Taken out as cash'))
  click('Save')

  await waitFor(() => expect(onClose).toHaveBeenCalled())
  expect(await requests[0].json()).toEqual({ is_transfer: true, is_cash: true })

  cleanup()
  open({ amount: 5000, is_transfer: true })
  expect(screen.getByLabelText('Cash that you paid in')).not.toBeChecked()

  cleanup()
  open({ is_manual: true, account_id: null, is_transfer: true })
  expect(screen.queryByLabelText('Taken out as cash')).not.toBeInTheDocument()
})
