import { fireEvent, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import type { Schema } from '../../api/types.ts'
import { overview } from '../../test/answers.ts'
import { renderApp } from '../../test/renderApp.tsx'
import { BudgetTable } from './BudgetTable.tsx'
import styles from './BudgetTable.module.css'

const rows = () =>
  screen
    .getAllByRole<HTMLTableRowElement>('row')
    .slice(1)
    .map((row) => Array.from(row.cells, (cell) => cell.textContent))

test('shows each category, the uncategorised expenses and the total', () => {
  renderApp(<BudgetTable period={overview.period} budget={overview.budget} />)

  expect(rows()).toEqual([
    ['Books', '50.00', '60.00', '-10.00'],
    ['Rent', '700.00', '820.00', '-120.00'],
    ['Travel', '200.00', '0.00', '200.00'],
    ['Uncategorised', '0.00', '20.00', '-20.00'],
    ['Total', '950.00', '900.00', '50.00'],
  ])
})

test('a group opens to show its categories', () => {
  const [books, rent, ...others] = overview.budget.categories
  renderApp(
    <BudgetTable
      period={overview.period}
      budget={{
        ...overview.budget,
        categories: [
          { ...books, group: 'Fun' },
          { ...rent, group: 'Fun' },
          ...others,
        ],
      }}
    />,
  )
  const group = screen.getByRole('button', { name: 'Fun' })
  expect(rows()[0].slice(1)).toEqual(['750.00', '880.00', '-130.00'])
  expect(group).toHaveAttribute('aria-expanded', 'false')
  expect(screen.queryByText('Books')).not.toBeInTheDocument()

  fireEvent.click(group)
  expect(group).toHaveAttribute('aria-expanded', 'true')
  expect(
    rows()
      .slice(1, 3)
      .map(([name]) => name),
  ).toEqual(['Books', 'Rent'])

  fireEvent.click(group)
  expect(screen.queryByText('Books')).not.toBeInTheDocument()
})

test('warns when more than 10 € too much was spent', () => {
  const [category] = overview.budget.categories
  const row = (id: string, remaining: number): Schema<'BudgetCategory'> => ({
    ...category,
    category_id: id,
    remaining,
  })
  renderApp(
    <BudgetTable
      period={overview.period}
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

test('sorts by a column, and the other way after a second click', () => {
  renderApp(<BudgetTable period={overview.period} budget={overview.budget} />)
  const sortBy = (name: string) =>
    fireEvent.click(screen.getByRole('button', { name }))
  const names = () => rows().map(([name]) => name)
  const sorted = () => screen.getByRole('columnheader', { name: 'Actual' })

  sortBy('Actual')
  expect(names()).toEqual(['Rent', 'Books', 'Uncategorised', 'Travel', 'Total'])
  expect(sorted()).toHaveAttribute('aria-sort', 'descending')

  sortBy('Actual')
  expect(names()).toEqual(['Travel', 'Uncategorised', 'Books', 'Rent', 'Total'])
  expect(sorted()).toHaveAttribute('aria-sort', 'ascending')

  sortBy('Category')
  expect(names()).toEqual(['Books', 'Rent', 'Travel', 'Uncategorised', 'Total'])
  expect(sorted()).not.toHaveAttribute('aria-sort')
})

test('hides categories without a budget or spending', () => {
  const [books, rent, travel] = overview.budget.categories
  const unused = { ...travel, planned: 0, remaining: 0 }
  renderApp(
    <BudgetTable
      period={overview.period}
      budget={{ ...overview.budget, categories: [books, rent, unused] }}
    />,
  )
  const names = () => rows().map(([name]) => name)
  expect(names()).toEqual(['Books', 'Rent', 'Total'])

  fireEvent.click(
    screen.getByRole('button', {
      name: 'Show all (1 without a budget or spending)',
    }),
  )
  expect(names()).toContain('Travel')

  fireEvent.click(
    screen.getByRole('button', {
      name: 'Hide categories without a budget or spending',
    }),
  )
  expect(names()).not.toContain('Travel')
})

test('has nothing to hide when every category has a budget or spending', () => {
  renderApp(<BudgetTable period={overview.period} budget={overview.budget} />)

  expect(rows().map(([name]) => name)).toContain('Travel')
  expect(screen.queryByText(/^Show all/)).not.toBeInTheDocument()
})

test('links each row to its transactions in the period', () => {
  renderApp(<BudgetTable period={overview.period} budget={overview.budget} />)
  const days = 'from=2026-12-01&to=2026-12-31'

  expect(screen.getByRole('link', { name: 'Books' })).toHaveAttribute(
    'href',
    `/transactions?category_id=00000000-0000-4000-8000-000000000001&${days}`,
  )
  expect(screen.getByRole('link', { name: 'Uncategorised' })).toHaveAttribute(
    'href',
    `/transactions?uncategorised=true&${days}`,
  )
})
