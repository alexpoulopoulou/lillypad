import { render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { overview } from '../../test/answers.ts'
import { SavingsCard } from './SavingsCard.tsx'

test('shows the savings, the tax and the split', () => {
  const { container } = render(<SavingsCard overview={overview} />)

  expect(
    screen.getByRole('heading', { name: 'Monthly savings' }),
  ).toBeInTheDocument()
  expect(screen.getByText(/^800\s€$/)).toBeInTheDocument()
  expect(container).toHaveTextContent(
    /1,100.50\s€ before setting aside 300.50\s€ for tax/,
  )
  expect(container).toHaveTextContent(/Business1,000\s€Private-200\s€/)
})

test('has another title when the period is not one month', () => {
  const period = { ...overview.period, is_one_month: false }
  render(<SavingsCard overview={{ ...overview, period }} />)

  expect(screen.getByRole('heading', { name: 'Savings' })).toBeInTheDocument()
})

test('shows that more was spent than earned', () => {
  const savings = { total: -123456, business: 0, private: -123456 }
  render(<SavingsCard overview={{ ...overview, savings }} />)

  expect(screen.getAllByText(/^-1,234.56\s€$/)).toHaveLength(2)
})
