import { render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import type { Schema } from '../../api/types.ts'
import { overview } from '../../test/answers.ts'
import { BudgetTable } from './BudgetTable.tsx'
import styles from './BudgetTable.module.css'

const rows = () =>
  screen
    .getAllByRole<HTMLTableRowElement>('row')
    .slice(1)
    .map((row) => Array.from(row.cells, (cell) => cell.textContent))

test('shows each category, the uncategorised expenses and the total', () => {
  render(<BudgetTable budget={overview.budget} />)

  expect(rows()).toEqual([
    ['Books', '50.00', '60.00', '-10.00'],
    ['Rent', '700.00', '820.00', '-120.00'],
    ['Travel', '200.00', '0.00', '200.00'],
    ['Uncategorised', '0.00', '20.00', '-20.00'],
    ['Total', '950.00', '900.00', '50.00'],
  ])
})

test('warns when more than 10 € too much was spent', () => {
  const [category] = overview.budget.categories
  const row = (id: string, remaining: number): Schema<'BudgetCategory'> => ({
    ...category,
    category_id: id,
    remaining,
  })
  render(
    <BudgetTable
      budget={{
        categories: [row('a', -1000), row('b', -1001)],
        total: { planned: 0, actual: 2001, remaining: -2001 },
      }}
    />,
  )

  expect(screen.getByText('-10.00')).not.toHaveClass(styles.overspent)
  expect(screen.getByText('-10.01')).toHaveClass(styles.overspent)
  expect(screen.getByText('-20.01')).toHaveClass(styles.overspent)
})
