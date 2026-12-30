import { fireEvent, screen, waitFor } from '@testing-library/react'
import { expect, test } from 'vitest'
import type { Schema } from '../../api/types.ts'
import { balances } from '../../test/answers.ts'
import { answer, refuse } from '../../test/fakeApi.ts'
import { renderApp } from '../../test/renderApp.tsx'
import { Accounts } from './Accounts.tsx'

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
