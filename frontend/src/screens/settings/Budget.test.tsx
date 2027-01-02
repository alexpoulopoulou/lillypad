import { fireEvent, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { categories, settings } from '../../test/answers.ts'
import { answer, refuse } from '../../test/fakeApi.ts'
import { renderApp } from '../../test/renderApp.tsx'
import { Budget } from './Budget.tsx'

const URL = '/api/v1/categories'

// It is still December when the months start on the 10th.
beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'], now: new Date('2027-01-02T10:00:00Z') })
  answer('get', '/api/v1/settings', { ...settings, month_start_day: 10 })
})
afterEach(() => {
  vi.useRealTimers()
})

const type = (label: string, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } })
const click = (name: string) =>
  fireEvent.click(screen.getByRole('button', { name }))
const clickAdd = async (name: string) =>
  fireEvent.click(await screen.findByRole('button', { name }))
const waitForClosing = () =>
  waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())

test('shows the categories of each type', async () => {
  answer('get', URL, categories)
  renderApp(<Budget />)

  const cards = (await screen.findAllByRole('listitem')).map(
    (item) => item.closest('section')?.textContent,
  )

  expect(cards).toEqual([
    expect.stringMatching(/^Fixed, every monthRent Private700\s€$/),
    expect.stringMatching(
      /^Variable, December 2026Books Same as November 202650\s€$/,
    ),
    expect.stringMatching(/^Salary Employer · Taxable$/),
  ])
})

test('adds up the budgets', async () => {
  answer('get', URL, categories)
  renderApp(<Budget />)

  // 700 for the rent, and 50 for books.
  expect(
    await screen.findByText(
      (_, element) =>
        element?.tagName === 'P' &&
        /^You plan to spend 750\s€ in December 2026$/.test(element.textContent),
    ),
  ).toBeInTheDocument()
})

test('says when there are none', async () => {
  answer('get', URL, [])
  renderApp(<Budget />)

  expect(
    await screen.findByText(/^No expense categories yet/),
  ).toBeInTheDocument()
  expect(screen.getByText(/^No income categories yet/)).toBeInTheDocument()
})

test.each([
  ['fixed', 'Budget for every month, in €', {}],
  ['variable', 'Budget for this month, in €', { budget_month: '2026-12-01' }],
])('adds an expense: %s', async (value, label, month) => {
  answer('get', URL, categories)
  const requests = answer('post', URL, categories[0])
  renderApp(<Budget />)

  await clickAdd('Add expense category')
  type('Name', 'Games')
  type('Type', value)
  type(label, '20.50')
  click('Save')

  await waitForClosing()
  expect(await requests[0].json()).toEqual({
    name: 'Games',
    type: value,
    default_scope: null,
    monthly_budget: 2050,
    ...month,
    is_taxable: false,
  })
})

test('adds income', async () => {
  answer('get', URL, categories)
  const requests = answer('post', URL, categories[0])
  renderApp(<Budget />)

  await clickAdd('Add income category')
  type('Name', 'Projects')
  expect(screen.getByLabelText('Type')).toHaveValue('income')
  expect(screen.queryByLabelText(/^Budget/)).not.toBeInTheDocument()
  type('Source', 'freelance')
  fireEvent.click(screen.getByLabelText('Taxable'))
  type('Scope of its transactions', 'business')
  click('Save')

  await waitForClosing()
  expect(await requests[0].json()).toEqual({
    name: 'Projects',
    type: 'income',
    default_scope: 'business',
    income_source: 'freelance',
    is_taxable: true,
  })
})

test('says when the name exists', async () => {
  answer('get', URL, categories)
  refuse('post', URL, 409, 'There is already a category with the name Books.')
  renderApp(<Budget />)

  await clickAdd('Add expense category')
  type('Name', 'Books')
  type('Budget for this month, in €', '10')
  click('Save')

  expect(await screen.findByRole('alert')).toHaveTextContent('already')
  expect(screen.getByLabelText('Name')).toHaveValue('Books')
})

const ONE = '/api/v1/categories/{category_id}'

async function open(name: RegExp) {
  answer('get', URL, categories)
  renderApp(<Budget />)
  fireEvent.click(await screen.findByRole('button', { name }))
}

test('changes a category', async () => {
  const requests = answer('put', ONE, categories[0])
  await open(/^Books/)
  expect(screen.getByLabelText('Budget for this month, in €')).toHaveValue('50')

  type('Name', 'Novels')
  expect(screen.getByLabelText('Month')).toHaveDisplayValue(
    'December 2026 (now)',
  )
  type('Budget for this month, in €', '60')
  click('Save')

  await waitForClosing()
  expect(requests[0].url).toContain(categories[0].id)
  expect(await requests[0].json()).toEqual({
    name: 'Novels',
    type: 'variable',
    default_scope: null,
    monthly_budget: 6000,
    budget_month: '2026-12-01',
    is_taxable: false,
  })
})

test('plans another month of a variable expense', async () => {
  const requests = answer('put', ONE, categories[0])
  const budgets = [
    { month: '2026-11-01', amount: 5000 },
    { month: '2027-02-01', amount: 9000 },
  ]
  answer('get', URL, [{ ...categories[0], budgets }])
  renderApp(<Budget />)
  fireEvent.click(await screen.findByRole('button', { name: /^Books/ }))
  const amount = () => screen.getByLabelText('Budget for this month, in €')
  const dialog = screen.getByRole('dialog')
  expect(dialog).toHaveTextContent('Same as November 2026 so far. Later months')

  type('Month', '2027-02-01')
  expect(amount()).toHaveValue('90')
  expect(dialog).not.toHaveTextContent('so far')
  type('Month', '2026-11-01')
  expect(amount()).toHaveValue('50')
  expect(dialog).toHaveTextContent('only for this month')

  type('Month', '2027-01-01')
  expect(dialog).toHaveTextContent('Same as December 2026 so far')
  type('Budget for this month, in €', '70')
  click('Save')

  await waitForClosing()
  expect(await requests[0].json()).toMatchObject({
    monthly_budget: 7000,
    budget_month: '2027-01-01',
  })
})

test('says from when a fixed budget changes', async () => {
  const requests = answer('put', ONE, categories[1])
  await open(/^Rent/)
  expect(screen.queryByLabelText('Month')).not.toBeInTheDocument()
  expect(screen.queryByText(/from this month on/)).not.toBeInTheDocument()

  type('Budget for every month, in €', '800')
  expect(screen.getByText(/from this month on/)).toBeInTheDocument()
  click('Save')

  await waitForClosing()
  const body: unknown = await requests[0].json()
  expect(body).toMatchObject({ monthly_budget: 80000 })
  expect(body).not.toHaveProperty('budget_month')
})

test('warns when a change also counts for the past', async () => {
  await open(/^Salary/)

  fireEvent.click(screen.getByLabelText('Taxable'))
  expect(screen.getByText(/figures of the past/)).toBeInTheDocument()
  fireEvent.click(screen.getByLabelText('Taxable'))
  expect(screen.queryByText(/figures of the past/)).not.toBeInTheDocument()

  type('Type', 'fixed')
  expect(screen.getByText(/figures of the past/)).toBeInTheDocument()
})

test('deletes a category after saying what else changes', async () => {
  const counts = answer('get', '/api/v1/transactions', { items: [], total: 7 })
  const requests = answer('delete', ONE, undefined)
  await open(/^Books/)

  click('Delete')
  const dialog = screen.getByRole('dialog')
  await waitFor(() =>
    expect(dialog).toHaveTextContent('7 transactions become uncategorised'),
  )
  expect(dialog).toHaveTextContent('Its rules')
  expect(counts[0].url).toContain(`category_id=${categories[0].id}`)
  expect(requests).toHaveLength(0)
  click('Delete')

  await waitForClosing()
  expect(requests[0].url).toContain(categories[0].id)
})

test('can keep a category', async () => {
  answer('get', '/api/v1/transactions', { items: [], total: 1 })
  await open(/^Books/)

  click('Delete')
  await screen.findByText(/^1 transaction becomes uncategorised/)
  click('Keep it')

  expect(screen.getByLabelText('Name')).toHaveValue('Books')
})
