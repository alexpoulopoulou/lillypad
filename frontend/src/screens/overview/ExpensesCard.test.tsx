import { fireEvent, render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { overview } from '../../test/answers.ts'
import { ExpensesCard } from './ExpensesCard.tsx'

test('shows the expenses, the plan and the split', () => {
  const { container } = render(<ExpensesCard overview={overview} />)

  expect(
    screen.getByRole('heading', { name: 'Monthly expenses' }),
  ).toBeInTheDocument()
  expect(screen.getByText(/^900\s€$/)).toBeInTheDocument()
  expect(screen.getByText(/^950\s€ planned$/)).toBeInTheDocument()
  expect(container).toHaveTextContent(/Business100\s€Private800\s€/)
})

test('has another title when the period is not one month', () => {
  const period = { ...overview.period, is_one_month: false }
  render(<ExpensesCard overview={{ ...overview, period }} />)

  expect(screen.getByRole('heading', { name: 'Expenses' })).toBeInTheDocument()
})

test('shows the expenses of each month by type', () => {
  render(<ExpensesCard overview={overview} />)

  expect(screen.getAllByRole('button', { pressed: true })).toHaveLength(3)

  const chart = screen.getByRole('group', { name: 'Expenses' })
  fireEvent.keyDown(chart, { key: 'Home' })
  expect(chart).toHaveTextContent(
    /January 2026\s*700\s€ Fixed\s*180\s€ Variable\s*20\s€ Uncategorised\s*900\s€ Total/,
  )
})
