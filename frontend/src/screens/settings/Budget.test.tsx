import { fireEvent, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { categories, settings, vatCategory } from '../../test/answers.ts'
import { answer } from '../../test/fakeApi.ts'
import { renderApp } from '../../test/renderApp.tsx'
import { Budget } from './Budget.tsx'

const URL = '/api/v1/categories'
const GROUPS = '/api/v1/category-groups'
const PLANNED_VAT = '/api/v1/categories/planned-vat'
const home = { id: '00000000-0000-4000-8000-000000000031', name: 'Home' }

// It is still December when the months start on the 10th.
beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'], now: new Date('2027-01-02T10:00:00Z') })
  answer('get', '/api/v1/settings', { ...settings, month_start_day: 10 })
  answer('get', GROUPS, [home])
  answer('get', PLANNED_VAT, [])
})
afterEach(() => {
  vi.useRealTimers()
})

const type = (label: string, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } })
const click = (name: string) =>
  fireEvent.click(screen.getByRole('button', { name }))
const waitForClosing = () =>
  waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())

test('shows each group with its sum', async () => {
  answer('get', URL, [
    ...categories,
    { ...categories[0], id: 'power', name: 'Power', group: home },
    { ...categories[1], id: 'flat', name: 'Flat', group: home },
  ])
  renderApp(<Budget />)

  const cards = (await screen.findAllByRole('heading', { level: 2 })).map(
    (heading) => heading.closest('section')?.textContent,
  )

  expect(cards).toEqual([
    expect.stringMatching(
      /^Home 750\s€Power Same as November 202650\s€Flat 700\s€$/,
    ),
    expect.stringMatching(/^Without a group 750\s€Books .*Rent 700\s€$/),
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
  expect(screen.getByRole('link', { name: 'Add categories' })).toHaveAttribute(
    'href',
    '/settings/categories',
  )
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
    group_id: null,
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

test('adds the VAT of the invoices of the month', async () => {
  const vat = { ...vatCategory, budgets: [{ month: '2000-01-01', amount: 0 }] }
  const category_id = vat.id
  answer('get', URL, [categories[1], vat])
  answer('get', PLANNED_VAT, [
    { category_id, month: '2026-11-01', amount: 9900 },
    { category_id, month: '2026-12-01', amount: 24000 },
  ])
  renderApp(<Budget />)

  const row = await screen.findByRole('button', { name: /^VAT/ })
  expect(row).toHaveTextContent(/^VAT Worked out from your invoices240\s€$/)
  expect(screen.getByText(/^You plan to spend/)).toHaveTextContent(/940\s€ in/)

  fireEvent.click(row)
  const dialog = screen.getByRole('dialog')
  expect(screen.getByLabelText('Budget for this month, in €')).toHaveValue('0')
  expect(dialog).toHaveTextContent(/of December 2026 add 240\s€ of VAT/)
  type('Month', '2026-11-01')
  expect(dialog).toHaveTextContent(/of November 2026 add 99\s€ of VAT/)
})
