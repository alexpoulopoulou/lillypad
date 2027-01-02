import { fireEvent, screen, within } from '@testing-library/react'
import { beforeEach, expect, test } from 'vitest'
import {
  balances,
  categories,
  freelance,
  memory,
  transaction,
  vatCategory,
} from '../test/answers.ts'
import { answer, refuse } from '../test/fakeApi.ts'
import { renderApp } from '../test/renderApp.tsx'
import { Review } from './Review.tsx'

const URL = '/api/v1/transactions'
const ONE = '/api/v1/transactions/{transaction_id}'

const REMEMBER = '/api/v1/rules/remember'

const first = { ...transaction, category_id: null, description: 'First' }
const second = {
  ...transaction,
  id: '00000000-0000-4000-8000-000000000022',
  category_id: null,
  description: 'Second',
  amount: 100000,
}

beforeEach(() => {
  answer('get', '/api/v1/categories', categories)
  answer('get', '/api/v1/balances', balances)
  answer('get', URL, { items: [first, second], total: 2 })
  answer('post', REMEMBER, { ...memory, undo: null })
})

const click = (name: string) =>
  fireEvent.click(screen.getByRole('button', { name }))

test('takes one out of the list once it has a category', async () => {
  const requests = answer('patch', ONE, transaction)
  renderApp(<Review />)
  expect(await screen.findByText(/First/)).toBeInTheDocument()
  expect(screen.getByText('2 transactions left')).toBeInTheDocument()

  answer('get', URL, { items: [second], total: 1 })
  click('Books')

  expect(await screen.findByText(/Second/)).toBeInTheDocument()
  expect(screen.getByText('1 transaction left')).toBeInTheDocument()
  expect(requests[0].url).toContain(first.id)
  expect(await requests[0].json()).toEqual({ category_id: categories[0].id })

  answer('get', URL, { items: [], total: 0 })
  click('Salary')

  expect(
    await screen.findByText('Every transaction has a category.'),
  ).toBeInTheDocument()
})

test('puts the likely categories first', async () => {
  const [books, rent, salary] = categories
  const inGroups = [
    { ...books, group: { id: 'fun', name: 'Fun' } },
    { ...rent, group: { id: 'home', name: 'Home' } },
    salary,
  ]
  answer('get', '/api/v1/categories', inGroups)
  renderApp(<Review />)
  await screen.findByText(/First/)
  const names = () =>
    within(screen.getByRole('group', { name: 'Choose a category' }))
      .getAllByRole('button')
      .map((button) => button.textContent)

  expect(names()).toEqual(['Books', 'Rent', 'Salary'])
  click('Skip for now')
  expect(names()).toEqual(['Salary', 'Books', 'Rent'])
})

test('keeps the transaction when saving failed', async () => {
  refuse('patch', ONE, 422, 'It failed.')
  renderApp(<Review />)
  await screen.findByText(/First/)

  click('Books')

  expect(await screen.findByRole('alert')).toHaveTextContent('It failed.')
  expect(screen.getByText(/First/)).toBeInTheDocument()
})

test('can skip, and start again', async () => {
  renderApp(<Review />)
  await screen.findByText(/First/)

  click('Skip for now')
  expect(screen.getByText(/Second/)).toBeInTheDocument()
  click('Skip for now')
  expect(screen.getByText('You skipped the last 2.')).toBeInTheDocument()

  click('Start again')
  expect(screen.getByText(/First/)).toBeInTheDocument()
})

test('opens the transaction for everything else', async () => {
  renderApp(<Review />)
  await screen.findByText(/First/)

  click('It’s a transfer, a tax payment or something else')

  expect(screen.getByRole('dialog')).toHaveTextContent('First')
})

test('remembers the category for similar ones', async () => {
  answer('patch', ONE, transaction)
  const requests = answer('post', REMEMBER, memory)
  renderApp(<Review />)
  await screen.findByText(/First/)
  expect(screen.getByLabelText(/^Remember/)).toBeChecked()

  // The second one got the category too.
  answer('get', URL, { items: [], total: 0 })
  click('Books')

  expect(
    await screen.findByText(/^“Corner Bookshop” will always be Books/),
  ).toBeInTheDocument()
  expect(screen.getByText('Every transaction has a category.')).toBeVisible()
  expect(await requests[0].json()).toEqual({ transaction_id: first.id })
})

test('can choose a category for one only', async () => {
  answer('patch', ONE, transaction)
  const requests = answer('post', REMEMBER, memory)
  renderApp(<Review />)
  await screen.findByText(/First/)

  fireEvent.click(screen.getByLabelText(/^Remember/))
  answer('get', URL, { items: [second], total: 1 })
  click('Books')

  expect(await screen.findByText(/Second/)).toBeInTheDocument()
  expect(requests).toHaveLength(0)
  expect(screen.getByLabelText(/^Remember/)).toBeChecked()
})

test('goes on when remembering failed', async () => {
  answer('patch', ONE, transaction)
  refuse('post', REMEMBER, 500)
  renderApp(<Review />)
  await screen.findByText(/First/)

  answer('get', URL, { items: [second], total: 1 })
  click('Books')

  expect(await screen.findByText(/Second/)).toBeInTheDocument()
  expect(screen.getByText(/couldn’t be remembered/)).toBeInTheDocument()
})

test('leads to Settings when there are no categories', async () => {
  answer('get', '/api/v1/categories', [])
  renderApp(<Review />)

  expect(
    await screen.findByRole('link', { name: 'Add categories' }),
  ).toHaveAttribute('href', '/settings/categories')
})

test('asks about VAT before it saves', async () => {
  const requests = answer('patch', ONE, transaction)
  answer('get', '/api/v1/categories', [...categories, freelance, vatCategory])
  answer('get', '/api/v1/transactions/unpaid-vat', [])
  renderApp(<Review />)
  await screen.findByText(/First/)

  click('VAT')
  expect(await screen.findByText(/^No invoice has/)).toBeInTheDocument()
  expect(screen.getByLabelText('Category')).toHaveDisplayValue('VAT')
  click('Close')
  click('Skip for now')
  click('Projects')

  expect(screen.getByLabelText(/^Includes VAT/)).not.toBeChecked()
  expect(requests).toHaveLength(0)
})
