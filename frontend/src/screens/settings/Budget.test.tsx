import { fireEvent, screen, waitFor } from '@testing-library/react'
import { expect, test } from 'vitest'
import { categories } from '../../test/answers.ts'
import { answer, refuse } from '../../test/fakeApi.ts'
import { renderApp } from '../../test/renderApp.tsx'
import { Budget } from './Budget.tsx'

const URL = '/api/v1/categories'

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
    expect.stringMatching(/^FixedRent Private700\s€ a month$/),
    expect.stringMatching(/^VariableBooks 50\s€ a month$/),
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
        /^You plan to spend 750\s€ a month$/.test(element.textContent),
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

test.each(['fixed', 'variable'])('adds an expense: %s', async (value) => {
  answer('get', URL, categories)
  const requests = answer('post', URL, categories[0])
  renderApp(<Budget />)

  await clickAdd('Add expense category')
  type('Name', 'Games')
  type('Type', value)
  type('Budget for a month, in €', '20.50')
  click('Save')

  await waitForClosing()
  expect(await requests[0].json()).toEqual({
    name: 'Games',
    type: value,
    default_scope: null,
    monthly_budget: 2050,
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
  type('Budget for a month, in €', '10')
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
  expect(screen.getByLabelText('Budget for a month, in €')).toHaveValue('50')

  type('Name', 'Novels')
  expect(screen.queryByText(/from this month on/)).not.toBeInTheDocument()
  type('Budget for a month, in €', '60')
  expect(screen.getByText(/from this month on/)).toBeInTheDocument()
  expect(screen.queryByText(/figures of the past/)).not.toBeInTheDocument()
  click('Save')

  await waitForClosing()
  expect(requests[0].url).toContain(categories[0].id)
  expect(await requests[0].json()).toEqual({
    name: 'Novels',
    type: 'variable',
    default_scope: null,
    monthly_budget: 6000,
    is_taxable: false,
  })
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
