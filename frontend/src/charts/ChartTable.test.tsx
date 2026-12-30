import { fireEvent, render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { makeMonths } from '../test/months.ts'
import { ChartTable } from './ChartTable.tsx'

test('has a row for each month, with a dash for no data', () => {
  const [january, february] = makeMonths(2)
  render(
    <ChartTable
      data={[
        { month: january, income: 123450, expenses: -500 },
        { month: february, income: null, expenses: null },
      ]}
      series={[
        { id: 'income', label: 'Income' },
        { id: 'expenses', label: 'Expenses' },
      ]}
    />,
  )

  fireEvent.click(screen.getByText('Show as table'))

  const rows = screen
    .getAllByRole<HTMLTableRowElement>('row')
    .map((row) =>
      Array.from(row.cells, (cell) => cell.textContent.replace('\u00a0', ' ')),
    )
  expect(rows).toEqual([
    ['Month', 'Income', 'Expenses'],
    ['January 2026', '1,234.50 €', '-5.00 €'],
    ['February 2026', '–', '–'],
  ])
})
