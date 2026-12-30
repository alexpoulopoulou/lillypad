import { fireEvent, screen, waitFor } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { categories } from '../../test/answers.ts'
import { answer } from '../../test/fakeApi.ts'
import { renderApp } from '../../test/renderApp.tsx'
import { MonthBudgets } from './MonthBudgets.tsx'

const URL = '/api/v1/budget-overrides'
const ONE = '/api/v1/budget-overrides/{category_id}/{year}/{month}'

const [books, rent] = categories
const december = { category_id: books.id, year: 2026, month: 12, amount: 9000 }

const type = (label: string, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } })
const click = (name: string) =>
  fireEvent.click(screen.getByRole('button', { name }))

async function open() {
  answer('get', URL, [
    december,
    { ...december, category_id: rent.id, month: 3 },
  ])
  renderApp(<MonthBudgets category={books} onClose={vi.fn()} />)
  // Only the ones of this category.
  expect(await screen.findByRole('listitem')).toHaveTextContent(
    /^December 2026: 90\s€/,
  )
}

test('adds a month', async () => {
  const requests = answer('put', ONE, december)
  await open()

  const year = String(new Date().getFullYear() + 1)
  type('Month', '8')
  type('Year', year)
  type('Budget, in €', '120')
  click('Add month')

  await waitFor(() => expect(requests).toHaveLength(1))
  expect(requests[0].url).toMatch(new RegExp(`${books.id}/${year}/8$`))
  expect(await requests[0].json()).toEqual({ amount: 12000 })
  await waitFor(() =>
    expect(screen.getByLabelText('Budget, in €')).toHaveValue(''),
  )
})

test('changes a month', async () => {
  const requests = answer('put', ONE, december)
  await open()

  click('Change December 2026')
  expect(screen.getByLabelText('Month')).toBeDisabled()
  expect(screen.getByLabelText('Budget, in €')).toHaveValue('90')
  type('Budget, in €', '95')
  click('Save month')

  await waitFor(() => expect(requests).toHaveLength(1))
  expect(requests[0].url).toMatch(/2026\/12$/)
  expect(await requests[0].json()).toEqual({ amount: 9500 })
})

test('deletes a month', async () => {
  const requests = answer('delete', ONE, undefined)
  await open()

  answer('get', URL, [])
  click('Delete December 2026')

  await waitFor(() =>
    expect(screen.queryByRole('listitem')).not.toBeInTheDocument(),
  )
  expect(requests[0].url).toMatch(/2026\/12$/)
})
