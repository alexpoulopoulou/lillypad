import { fireEvent, screen, waitFor } from '@testing-library/react'
import { beforeEach, expect, test } from 'vitest'
import {
  balances,
  categories,
  invoice,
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

// The page also asks how many need a category, which isn't about the list.
const listsIn = (requests: Request[]) =>
  requests
    .map(({ url }) => new window.URL(url))
    .filter(({ searchParams }) => searchParams.has('offset'))

const lastQuery = (requests: Request[]) => listsIn(requests).at(-1)?.search

const choose = (label: string, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } })

const [books] = categories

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
  // Neither needs a category.
  expect(transfer).not.toHaveTextContent('Uncategorised')
  expect(tax).not.toHaveTextContent('Uncategorised')
  expect(manual).toHaveTextContent(
    /^No description Added by hand\+5.00\s€10 Dec 2026UncategorisedCash$/,
  )
})

test('marks cash that was taken out or paid in', async () => {
  const cash = { ...transaction, is_transfer: true, is_cash: true }
  answer('get', URL, {
    items: [cash, { ...cash, id: '2', amount: 500 }],
    total: 2,
  })
  renderApp(<Transactions />)

  const [out, back] = await screen.findAllByRole('listitem')
  expect(out).toHaveTextContent(/Cash withdrawal-12.50/)
  expect(back).toHaveTextContent(/Cash deposit\+5.00/)
})

test('shows the VAT of an income', async () => {
  const vat = { amount: 24000, payment_id: 'x', paid_amount: 14999 }
  answer('get', URL, {
    items: [invoice, { ...invoice, id: '2', vat }],
    total: 2,
  })
  renderApp(<Transactions />)

  const [unpaid, paid] = await screen.findAllByRole('listitem')
  expect(unpaid).toHaveTextContent(/VAT 240.00\s€\+/)
  expect(paid).toHaveTextContent(/VAT 149.99\s€ paid\+/)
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
  expect(lastQuery(next)).toBe('?offset=1')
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

test('filters by category, and clears the filters', async () => {
  const requests = answer('get', URL, transactions)
  renderApp(<Transactions />)
  await screen.findByRole('listitem')
  expect(screen.queryByText('Clear filters')).not.toBeInTheDocument()

  choose('Category', books.id)
  await waitFor(() =>
    expect(lastQuery(requests)).toBe(`?category_id=${books.id}&offset=0`),
  )

  fireEvent.click(screen.getByRole('button', { name: 'Clear filters' }))
  expect(screen.getByLabelText('Category')).toHaveValue('')
})

test('reads the filters from the address', async () => {
  const requests = answer('get', URL, { items: [], total: 0 })
  renderApp(<Transactions />, `/?category_id=${books.id}`)

  expect(
    await screen.findByText('No transaction matches these filters.'),
  ).toBeInTheDocument()
  expect(screen.getByLabelText('Category')).toHaveValue(books.id)
  expect(lastQuery(requests)).toBe(`?category_id=${books.id}&offset=0`)
})

test('filters by account and scope', async () => {
  const requests = answer('get', URL, transactions)
  renderApp(<Transactions />)
  await screen.findByRole('listitem')
  const [daily] = balances.accounts

  choose('Account', daily.account_id)
  await waitFor(() =>
    expect(lastQuery(requests)).toBe(
      `?account_id=${daily.account_id}&offset=0`,
    ),
  )

  choose('Scope', 'business')
  await waitFor(() =>
    expect(lastQuery(requests)).toBe(
      `?account_id=${daily.account_id}&scope=business&offset=0`,
    ),
  )

  choose('Account', '')
  await waitFor(() =>
    expect(lastQuery(requests)).toBe('?scope=business&offset=0'),
  )
})

test('filters by date', async () => {
  const requests = answer('get', URL, transactions)
  renderApp(<Transactions />)
  await screen.findByRole('listitem')

  choose('From', '2026-12-05')
  await waitFor(() =>
    expect(lastQuery(requests)).toBe('?from=2026-12-05&offset=0'),
  )
  choose('To', '2026-12-20')
  await waitFor(() =>
    expect(lastQuery(requests)).toBe('?from=2026-12-05&to=2026-12-20&offset=0'),
  )
})

test('refuses a last day before the first one', async () => {
  const requests = answer('get', URL, transactions)
  renderApp(<Transactions />, '/?from=2026-12-05')
  await screen.findByRole('listitem')

  choose('To', '2026-12-04')

  expect(screen.getByLabelText('To')).toHaveAccessibleDescription(
    'The last day is before the first one.',
  )
  expect(listsIn(requests)).toHaveLength(1)

  fireEvent.click(screen.getByRole('button', { name: 'Clear filters' }))
  expect(screen.getByLabelText('To')).toHaveValue('')
  await waitFor(() => expect(lastQuery(requests)).toBe('?offset=0'))
})

test('filters for uncategorised ones, instead of a category', async () => {
  const requests = answer('get', URL, transactions)
  renderApp(<Transactions />, `/?category_id=${books.id}`)
  await screen.findByRole('listitem')

  fireEvent.click(screen.getByLabelText('Only without a category'))

  await waitFor(() =>
    expect(lastQuery(requests)).toBe('?uncategorised=true&offset=0'),
  )
  expect(screen.getByLabelText('Category')).toBeDisabled()
  expect(screen.getByLabelText('Category')).toHaveValue('')

  fireEvent.click(screen.getByLabelText('Only without a category'))
  expect(screen.getByLabelText('Category')).toBeEnabled()
})

test('opens a transaction', async () => {
  answer('get', URL, transactions)
  renderApp(<Transactions />)

  fireEvent.click(await screen.findByRole('button', { name: /Card payment/ }))
  expect(screen.getByRole('dialog')).toHaveTextContent('Corner Bookshop')

  fireEvent.click(screen.getByRole('button', { name: 'Close' }))
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
})

test('folds the filters, and says how many are on', async () => {
  answer('get', URL, transactions)
  renderApp(<Transactions />, `/?category_id=${books.id}&from=2026-12-01`)

  const button = await screen.findByRole('button', { name: 'Filters (2)' })
  expect(button).toHaveAttribute('aria-expanded', 'false')
  fireEvent.click(button)
  expect(button).toHaveAttribute('aria-expanded', 'true')

  fireEvent.click(screen.getByRole('button', { name: 'Clear filters' }))
  expect(button).toHaveTextContent(/^Filters$/)
})

test('says how many are waiting for a category', async () => {
  const requests = answer('get', URL, { items: [transaction], total: 15 })
  renderApp(<Transactions />)

  const link = await screen.findByRole('link', {
    name: 'Review 15 without a category',
  })
  expect(link).toHaveTextContent('Review 15')
  expect(link).toHaveAttribute('href', '/transactions/review')
  expect(requests.map(({ url }) => new window.URL(url).search)).toContain(
    '?uncategorised=true&limit=1',
  )
})

test('does not offer a review when nothing is waiting', async () => {
  answer('get', URL, { items: [], total: 0 })
  renderApp(<Transactions />)
  await screen.findByText('No transactions yet.')

  await waitFor(() =>
    expect(
      screen.queryByRole('link', { name: /^Review/ }),
    ).not.toBeInTheDocument(),
  )
})
