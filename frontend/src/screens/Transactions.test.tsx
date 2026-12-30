import { fireEvent, screen } from '@testing-library/react'
import { beforeEach, expect, test } from 'vitest'
import {
  balances,
  categories,
  transaction,
  transactions,
} from '../test/answers.ts'
import { answer, refuse } from '../test/fakeApi.ts'
import { renderApp } from '../test/renderApp.tsx'
import { Transactions } from './Transactions.tsx'

const URL = '/api/v1/transactions'

beforeEach(() => {
  answer('get', '/api/v1/categories', categories)
  answer('get', '/api/v1/balances', balances)
})

test('shows a transaction', async () => {
  answer('get', URL, transactions)
  renderApp(<Transactions />)
  expect(screen.getByText('Loading…')).toBeInTheDocument()

  expect(await screen.findByRole('listitem')).toHaveTextContent(
    /^Card payment Corner Bookshop -12.50\s€10 Dec 2026BooksDaily$/,
  )
})

test('marks transfers, tax payments and manual entries', async () => {
  const other = { ...transaction, category_id: null, counterparty: null }
  answer('get', URL, {
    items: [
      { ...other, id: '1', is_transfer: true },
      { ...other, id: '2', is_tax_payment: true },
      {
        ...other,
        id: '3',
        is_manual: true,
        account_id: null,
        description: '',
        amount: 500,
      },
    ],
    total: 3,
  })
  renderApp(<Transactions />)

  const [transfer, tax, manual] = await screen.findAllByRole('listitem')
  expect(transfer).toHaveTextContent(/^Card payment Transfer-12.50/)
  expect(tax).toHaveTextContent(/^Card payment Tax payment-12.50/)
  expect(manual).toHaveTextContent(
    /^No description Added by hand\+5.00\s€10 Dec 2026UncategorisedNo account$/,
  )
})

test('says when there are none', async () => {
  answer('get', URL, { items: [], total: 0 })
  renderApp(<Transactions />)

  expect(await screen.findByText('No transactions yet.')).toBeInTheDocument()
})

test('can try again after an error', async () => {
  refuse('get', URL, 422, 'It failed.')
  renderApp(<Transactions />)
  expect(await screen.findByRole('alert')).toHaveTextContent('It failed.')

  answer('get', URL, transactions)
  fireEvent.click(screen.getByRole('button', { name: 'Try again' }))

  expect(await screen.findByRole('listitem')).toBeInTheDocument()
})

test('loads more, until there are no more', async () => {
  answer('get', URL, { items: [transaction], total: 2 })
  renderApp(<Transactions />)
  expect(await screen.findByText('1 of 2 transactions')).toBeInTheDocument()

  const next = answer('get', URL, {
    items: [{ ...transaction, id: '2', description: 'An older one' }],
    total: 2,
  })
  fireEvent.click(screen.getByRole('button', { name: 'Show more' }))

  expect(await screen.findByText('An older one')).toBeInTheDocument()
  expect(new window.URL(next[0].url).searchParams.get('offset')).toBe('1')
  expect(screen.getAllByRole('listitem')).toHaveLength(2)
  expect(screen.getByText('2 of 2 transactions')).toBeInTheDocument()
  expect(
    screen.queryByRole('button', { name: 'Show more' }),
  ).not.toBeInTheDocument()
})

test('keeps the list when loading more failed', async () => {
  answer('get', URL, { items: [transaction], total: 2 })
  renderApp(<Transactions />)
  await screen.findByRole('listitem')

  refuse('get', URL, 422, 'It failed.')
  fireEvent.click(screen.getByRole('button', { name: 'Show more' }))

  expect(await screen.findByRole('alert')).toHaveTextContent('It failed.')
  expect(screen.getByRole('listitem')).toBeInTheDocument()
})
