import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { expect, test } from 'vitest'
import type { Schema } from '../../api/types.ts'
import { balances } from '../../test/answers.ts'
import { answer, refuse } from '../../test/fakeApi.ts'
import { renderApp } from '../../test/renderApp.tsx'
import { Accounts } from './Accounts.tsx'
import { SyncResult } from './SyncResult.tsx'

const URL = '/api/v1/balances'

const [daily, studio] = balances.accounts

function open(accounts: Schema<'AccountCard'>[], path = '/') {
  answer('get', URL, { ...balances, accounts })
  return renderApp(<Accounts />, path)
}

const type = (label: string, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } })
const click = (name: string | RegExp) =>
  fireEvent.click(screen.getByRole('button', { name }))

test('shows the accounts of each bank', async () => {
  open([daily, studio, { ...daily, account_id: '3', name: 'Savings' }])

  const items = await screen.findAllByRole('listitem')

  expect(items.map((item) => item.closest('section')?.firstChild)).toEqual([
    screen.getByRole('heading', { name: 'Test Bank' }),
    screen.getByRole('heading', { name: 'Test Bank' }),
    screen.getByRole('heading', { name: 'Other Bank' }),
  ])
  expect(items[0]).toHaveTextContent(
    /^Daily Last synced 20 Dec 2026, 12:05. Access to the bank until 1 Jun 2027.Private/,
  )
  expect(items[2]).toHaveTextContent(/^Studio Never synced\./)
})

test('says what is wrong with an account', async () => {
  const ending = { status: 'expiring', valid_until: '2027-01-05T10:00:00Z' }
  const ended = { status: 'expired', valid_until: '2020-01-05T10:00:00Z' }
  open([
    { ...daily, consent: ending as Schema<'ConsentInfo'> },
    {
      ...studio,
      consent: ended as Schema<'ConsentInfo'>,
      last_sync_error: 'No answer.',
    },
  ])

  const [first, second] = await screen.findAllByRole('listitem')

  expect(first).toHaveTextContent('Access to the bank ends on 5 Jan 2027.')
  expect(second).toHaveTextContent('The last sync failed. No answer.')
  expect(second).toHaveTextContent('Access to the bank ended on 5 Jan 2020.')
})

test('says when no bank is linked', async () => {
  open([])

  expect(await screen.findByText('No bank is linked yet.')).toBeInTheDocument()
})

const ONE = '/api/v1/accounts/{account_id}'

test('changes the name and the scope of an account', async () => {
  const { account_id: id, bank } = daily
  const requests = answer('put', ONE, {
    id,
    bank,
    name: 'Everyday',
    scope: 'business',
  })
  open([daily])
  await screen.findByRole('listitem')

  click(/^Daily/)
  type('Name', 'Everyday')
  expect(screen.queryByText(/its transactions/)).not.toBeInTheDocument()
  type('Scope', 'business')
  expect(screen.getByText(/its transactions/)).toBeInTheDocument()
  click('Save')

  await waitFor(() =>
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument(),
  )
  expect(requests[0].url).toContain(id)
  expect(await requests[0].json()).toEqual({
    name: 'Everyday',
    scope: 'business',
  })
})

test('says when the name is refused', async () => {
  refuse('put', ONE, 422, 'The request is not valid.', [
    { field: 'body.name', message: 'Too short.' },
  ])
  open([daily])
  await screen.findByRole('listitem')

  click(/^Daily/)
  type('Name', ' ')
  click('Save')

  await waitFor(() =>
    expect(screen.getByLabelText('Name')).toHaveAccessibleDescription(
      'Too short.',
    ),
  )
})

const SYNC = '/api/v1/bank/sync'

async function sync() {
  open([daily, studio])
  await screen.findAllByRole('listitem')
  click('Sync now')
}

test.each([
  [0, 0, 'No new transactions.'],
  [1, 0, '1 new transaction.'],
  [3, 2, '5 new transactions.'],
])('says how many are new: %i and %i', async (first, second, message) => {
  answer('post', SYNC, [
    { account_id: '1', name: 'Daily', added: first, error: null },
    { account_id: '2', name: 'Studio', added: second, error: null },
  ])
  await sync()

  expect(await screen.findByText(message)).toBeInTheDocument()
  expect(screen.queryByText(/can take a minute/)).not.toBeInTheDocument()
})

test('says that a sync is running', () => {
  renderApp(<SyncResult running error={null} results={undefined} />)

  expect(screen.getByRole('status')).toHaveTextContent('can take a minute')
})

test('says which account failed', async () => {
  answer('post', SYNC, [
    { account_id: '1', name: 'Daily', added: 2, error: null },
    { account_id: '2', name: 'Studio', added: 0, error: 'No answer.' },
  ])
  await sync()

  expect(await screen.findByText('2 new transactions.')).toBeInTheDocument()
  expect(screen.getByText('Studio: No answer.')).toBeInTheDocument()
})

test('says when a sync is running already', async () => {
  refuse('post', SYNC, 409, 'A sync is already running.')
  await sync()

  expect(await screen.findByRole('alert')).toHaveTextContent('already running')
})

test('has nothing to sync without a bank', async () => {
  open([])
  await screen.findByText('No bank is linked yet.')

  expect(
    screen.queryByRole('button', { name: 'Sync now' }),
  ).not.toBeInTheDocument()
})

const DISCONNECT = '/api/v1/bank/disconnect'

async function disconnect() {
  fireEvent.click(await screen.findByRole('button', { name: 'Disconnect' }))
  const dialog = screen.getByRole('dialog', { name: 'Disconnect Test Bank?' })
  expect(dialog).not.toHaveTextContent('undo')
  answer('get', URL, { ...balances, accounts: [{ ...daily, consent: null }] })
  fireEvent.click(within(dialog).getByRole('button', { name: 'Disconnect' }))
}

test('disconnects a bank, which can be linked again', async () => {
  const requests = answer('post', DISCONNECT, { is_open: false })
  open([daily])

  await disconnect()

  expect(
    await screen.findByRole('button', { name: 'Link again' }),
  ).toBeInTheDocument()
  expect(await requests[0].json()).toEqual({ bank: 'Test Bank' })
  expect(screen.getByRole('listitem')).toHaveTextContent('Not linked.')
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  expect(
    screen.queryByRole('button', { name: 'Disconnect' }),
  ).not.toBeInTheDocument()
  expect(screen.queryByText(/couldn’t be ended/)).not.toBeInTheDocument()
})

test('says when the access stays open at the bank', async () => {
  answer('post', DISCONNECT, { is_open: true })
  open([daily])

  await disconnect()

  expect(await screen.findByText(/couldn’t be ended/)).toBeInTheDocument()
})

test('says why a bank was not disconnected', async () => {
  refuse('post', DISCONNECT, 409, 'A sync is already running.')
  open([daily])

  await disconnect()

  expect(await screen.findByRole('alert')).toHaveTextContent(
    'A sync is already running.',
  )
})
