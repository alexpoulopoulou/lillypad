import { fireEvent, screen, waitFor } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { balances, categories, transaction } from '../../test/answers.ts'
import { answer, refuse } from '../../test/fakeApi.ts'
import { renderApp } from '../../test/renderApp.tsx'
import { AddTransaction } from './AddTransaction.tsx'

const URL = '/api/v1/transactions'

function open() {
  const onClose = vi.fn()
  renderApp(
    <AddTransaction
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

test('adds cash that was spent, as private', async () => {
  const requests = answer('post', URL, transaction)
  const onClose = open()

  type('Amount, in €', '12.50')
  type('Date', '2026-12-10')
  type('Description', 'Market')
  click('Add')

  await waitFor(() => expect(onClose).toHaveBeenCalled())
  // Without a category, so that a rule can still give one.
  expect(await requests[0].json()).toEqual({
    booking_date: '2026-12-10',
    amount: -1250,
    description: 'Market',
    scope: 'private',
  })
})

test('adds money that came in, with every field', async () => {
  const requests = answer('post', URL, transaction)
  const onClose = open()
  const [, , salary] = categories
  const [daily] = balances.accounts

  click('Money in')
  type('Amount, in €', '1,000')
  type('Date', '2026-12-10')
  type('Paid to or received from', 'A friend')
  type('Category', salary.id)
  type('Account', daily.account_id)
  click('Add')

  await waitFor(() => expect(onClose).toHaveBeenCalled())
  expect(await requests[0].json()).toEqual({
    booking_date: '2026-12-10',
    amount: 100000,
    description: '',
    counterparty: 'A friend',
    category_id: salary.id,
    account_id: daily.account_id,
  })
})

test('leaves the scope to the category or the account', () => {
  open()
  const scope = screen.getByLabelText('Scope')
  const category = categories.find((item) => item.default_scope)
  expect(scope).toHaveValue('private')

  type('Account', balances.accounts[0].account_id)
  expect(scope).toHaveDisplayValue('Same as the category or the account')
  type('Account', '')
  expect(scope).toHaveValue('private')

  type('Category', category?.id ?? '')
  expect(scope).toHaveDisplayValue('Same as the category or the account')

  type('Scope', 'business')
  type('Category', '')
  expect(scope).toHaveValue('business')
})

test('explains what to do with a withdrawal, only for cash that was spent', () => {
  open()
  const hint = /mark that withdrawal as a transfer/
  expect(screen.getByText(hint)).toBeInTheDocument()

  type('Account', balances.accounts[0].account_id)
  expect(screen.queryByText(hint)).not.toBeInTheDocument()

  type('Account', '')
  click('Money in')
  expect(screen.queryByText(hint)).not.toBeInTheDocument()
})

test('shows what is wrong with a field', async () => {
  refuse('post', URL, 422, 'Some values are not valid.', [
    { field: 'body.booking_date', message: 'Too early.' },
  ])
  const onClose = open()

  type('Amount, in €', '5')
  click('Add')

  await waitFor(() =>
    expect(screen.getByLabelText('Date')).toHaveAccessibleDescription(
      'Too early.',
    ),
  )
  expect(onClose).not.toHaveBeenCalled()
})

test('does not send an unclear amount', () => {
  const onClose = open()
  const amount = screen.getByLabelText('Amount, in €')

  type('Amount, in €', '12,50')
  fireEvent.blur(amount)
  click('Add')

  expect(amount).toHaveAccessibleDescription('Type an amount such as 12.50.')
  expect(onClose).not.toHaveBeenCalled()
})
