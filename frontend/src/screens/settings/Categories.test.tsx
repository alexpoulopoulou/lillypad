import { fireEvent, screen, waitFor } from '@testing-library/react'
import { expect, test } from 'vitest'
import { categories } from '../../test/answers.ts'
import { answer, refuse } from '../../test/fakeApi.ts'
import { renderApp } from '../../test/renderApp.tsx'
import { Categories } from './Categories.tsx'

const URL = '/api/v1/categories'

const type = (label: string, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } })
const click = (name: string) =>
  fireEvent.click(screen.getByRole('button', { name }))
const waitForClosing = () =>
  waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())

test('shows the categories of each type', async () => {
  answer('get', URL, categories)
  renderApp(<Categories />)

  const cards = (await screen.findAllByRole('listitem')).map(
    (item) => item.closest('section')?.textContent,
  )

  expect(cards).toEqual([
    expect.stringMatching(/^FixedRent Private700\s€ a month$/),
    expect.stringMatching(/^VariableBooks 50\s€ a month$/),
    expect.stringMatching(/^IncomeSalary Employer · Taxable$/),
  ])
})

test('says when there are none', async () => {
  answer('get', URL, [])
  renderApp(<Categories />)

  expect(await screen.findByText('No categories yet.')).toBeInTheDocument()
})

test.each(['fixed', 'variable'])('adds an expense: %s', async (value) => {
  answer('get', URL, categories)
  const requests = answer('post', URL, categories[0])
  renderApp(<Categories />)

  click('Add category')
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
  renderApp(<Categories />)

  click('Add category')
  type('Name', 'Projects')
  type('Type', 'income')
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

  click('Add category')
  type('Name', 'Books')
  type('Budget for a month, in €', '10')
  click('Save')

  expect(await screen.findByRole('alert')).toHaveTextContent('already')
  expect(screen.getByLabelText('Name')).toHaveValue('Books')
})
