import { render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { insights } from '../../test/answers.ts'
import { SpendingCard } from './SpendingCard.tsx'

const { spending } = insights
const nothing = { total: 0, largest: [] }

const rows = () =>
  screen
    .getAllByRole<HTMLTableRowElement>('row')
    .map((row) =>
      Array.from(row.cells, (cell) => cell.textContent.replace('\u00a0', ' ')),
    )

test('lists each type with its largest categories', () => {
  render(<SpendingCard spending={spending} />)

  expect(rows()).toEqual([
    ['Fixed', '75%', '750.00 €'],
    ['Rent', '700.00 €'],
    ['Variable', '25%', '250.00 €'],
    ['Books', '150.00 €'],
    ['Travel', '100.00 €'],
  ])
  expect(screen.getAllByRole('img')).toHaveLength(2)
})

test('shows uncategorised expenses when there are any', () => {
  render(
    <SpendingCard
      spending={{ ...spending, uncategorised: { total: 100000, largest: [] } }}
    />,
  )

  expect(rows().at(-1)).toEqual(['Uncategorised', '50%', '1,000.00 €'])
})

test('says when there are no expenses', () => {
  render(
    <SpendingCard
      spending={{ fixed: nothing, variable: nothing, uncategorised: nothing }}
    />,
  )

  expect(screen.getByText('No expenses in this period.')).toBeInTheDocument()
  expect(screen.queryByRole('table')).not.toBeInTheDocument()
})
