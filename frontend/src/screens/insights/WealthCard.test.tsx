import { render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { insights } from '../../test/answers.ts'
import { WealthCard } from './WealthCard.tsx'

const [october, november] = insights.wealth

const lastRow = () =>
  Array.from(
    screen.getAllByRole<HTMLTableRowElement>('row', { hidden: true }).at(-1)
      ?.cells ?? [],
    (cell) => cell.textContent.replace('\u00a0', ' '),
  )

test('shows one month', () => {
  const { container } = render(<WealthCard wealth={[october]} />)

  // In large type, and on the line.
  expect(screen.getAllByText(/^500\s€$/)).toHaveLength(2)
  expect(container.querySelectorAll('circle')).toHaveLength(1)
  expect(lastRow()).toEqual(['October 2026', '500.00 €', '500.00 €'])
})

test('shows a line that falls below zero', () => {
  render(
    <WealthCard
      wealth={[october, { ...november, net: -70000, total: -20000 }]}
    />,
  )

  expect(screen.getAllByText(/^-200\s€$/)).toHaveLength(2)
  expect(lastRow()).toEqual(['November 2026', '-700.00 €', '-200.00 €'])
})
