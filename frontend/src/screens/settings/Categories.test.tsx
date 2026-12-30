import { screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { categories } from '../../test/answers.ts'
import { answer } from '../../test/fakeApi.ts'
import { renderApp } from '../../test/renderApp.tsx'
import { Categories } from './Categories.tsx'

const URL = '/api/v1/categories'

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
