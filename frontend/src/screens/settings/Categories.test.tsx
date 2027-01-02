import { fireEvent, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { categories, settings } from '../../test/answers.ts'
import { answer, refuse } from '../../test/fakeApi.ts'
import { renderApp } from '../../test/renderApp.tsx'
import { Categories } from './Categories.tsx'

const URL = '/api/v1/categories'
const GROUPS = '/api/v1/category-groups'
const home = { id: '00000000-0000-4000-8000-000000000031', name: 'Home' }
const GROUP = '/api/v1/category-groups/{group_id}'

// It is still December when the months start on the 10th.
beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'], now: new Date('2027-01-02T10:00:00Z') })
  answer('get', '/api/v1/settings', { ...settings, month_start_day: 10 })
  answer('get', GROUPS, [home])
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

test('shows what is in each group', async () => {
  answer('get', URL, [{ ...categories[1], group: home }, categories[0]])
  renderApp(<Categories />)

  const cards = (await screen.findAllByRole('heading', { level: 3 })).map(
    (heading) => heading.closest('section')?.textContent,
  )

  expect(cards).toEqual([
    'HomeAddEditRent Fixed · Private',
    'Without a groupBooks Variable',
  ])
  expect(screen.getByText(/^No income categories yet/)).toBeInTheDocument()
})

test('shows a group with nothing in it, and the income', async () => {
  answer('get', URL, [categories[2]])
  renderApp(<Categories />)

  expect(await screen.findByText('Nothing in it yet.')).toBeInTheDocument()
  expect(screen.getByRole('button', { name: /^Salary/ })).toHaveTextContent(
    'Employer · Taxable',
  )
})

test('says when there is nothing', async () => {
  answer('get', URL, [])
  answer('get', GROUPS, [])
  renderApp(<Categories />)

  expect(await screen.findByText(/^Nothing here yet/)).toBeInTheDocument()
})

test('adds a category to a group', async () => {
  answer('get', URL, categories)
  const requests = answer('post', URL, categories[0])
  renderApp(<Categories />)

  await clickAdd('Add to Home')
  type('Name', 'Water')
  expect(screen.getByLabelText('Group')).toHaveDisplayValue('Home')
  // It needs no budget yet.
  click('Save')

  await waitForClosing()
  expect(await requests[0].json()).toMatchObject({
    name: 'Water',
    group_id: home.id,
    monthly_budget: 0,
  })
})

test('moves a category to a group', async () => {
  answer('get', URL, categories)
  const requests = answer(
    'put',
    '/api/v1/categories/{category_id}',
    categories[1],
  )
  renderApp(<Categories />)
  await clickAdd('Rent Fixed · Private')

  await screen.findByRole('option', { name: 'Home' })
  type('Group', home.id)
  click('Save')

  await waitForClosing()
  expect(await requests[0].json()).toMatchObject({ group_id: home.id })
})

test('adds a group', async () => {
  answer('get', URL, categories)
  const requests = answer('post', GROUPS, home)
  renderApp(<Categories />)

  await clickAdd('Add group')
  type('Name', 'Home')
  click('Save')

  await waitForClosing()
  expect(await requests[0].json()).toEqual({ name: 'Home' })
})

test('renames a group, and says when the name exists', async () => {
  answer('get', URL, categories)
  refuse('put', GROUP, 409, 'There is already a group with the name Fun.')
  renderApp(<Categories />)

  await clickAdd('Edit Home')
  type('Name', 'Fun')
  click('Save')
  expect(await screen.findByRole('alert')).toHaveTextContent('already')

  const requests = answer('put', GROUP, home)
  type('Name', 'House')
  click('Save')
  await waitForClosing()
  expect(await requests[0].json()).toEqual({ name: 'House' })
})

test('deletes a group, but not its categories', async () => {
  answer('get', URL, categories)
  const requests = answer('delete', GROUP, undefined)
  renderApp(<Categories />)

  await clickAdd('Edit Home')
  click('Delete')
  expect(screen.getByRole('dialog')).toHaveTextContent('Its categories stay')
  expect(requests).toHaveLength(0)
  click('Delete')

  await waitForClosing()
  expect(requests[0].url).toContain(home.id)
})

test.each([
  ['fixed', 'Budget for every month, in €', {}],
  ['variable', 'Budget for this month, in €', { budget_month: '2026-12-01' }],
])('adds an expense: %s', async (value, label, month) => {
  answer('get', URL, categories)
  const requests = answer('post', URL, categories[0])
  renderApp(<Categories />)

  await clickAdd('Add expense category')
  type('Name', 'Games')
  type('Type', value)
  type(label, '20.50')
  click('Save')

  await waitForClosing()
  expect(await requests[0].json()).toEqual({
    name: 'Games',
    type: value,
    group_id: null,
    default_scope: null,
    monthly_budget: 2050,
    ...month,
    is_taxable: false,
  })
})

test('adds income', async () => {
  answer('get', URL, categories)
  const requests = answer('post', URL, categories[0])
  renderApp(<Categories />)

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
  renderApp(<Categories />)

  await clickAdd('Add expense category')
  type('Name', 'Books')
  type('Budget for this month, in €', '10')
  click('Save')

  expect(await screen.findByRole('alert')).toHaveTextContent('already')
  expect(screen.getByLabelText('Name')).toHaveValue('Books')
})

test('warns when a change also counts for the past', async () => {
  answer('get', URL, categories)
  renderApp(<Categories />)
  await clickAdd('Salary Employer · Taxable')

  fireEvent.click(screen.getByLabelText('Taxable'))
  expect(screen.getByText(/figures of the past/)).toBeInTheDocument()
  fireEvent.click(screen.getByLabelText('Taxable'))
  expect(screen.queryByText(/figures of the past/)).not.toBeInTheDocument()

  type('Type', 'fixed')
  expect(screen.getByText(/figures of the past/)).toBeInTheDocument()
})
