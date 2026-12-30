import { fireEvent, render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { makeMonths } from '../test/months.ts'
import { CashFlowChart } from './CashFlowChart.tsx'

const [january, february, march] = makeMonths(3)

const data = [
  { month: january, income: null, expenses: null, net: null },
  { month: february, income: 300000, expenses: 200000, net: 100000 },
  { month: march, income: 100000, expenses: 150000, net: -50000 },
]

test('puts a negative difference below zero', () => {
  const { container } = render(<CashFlowChart label="Cash flow" data={data} />)
  const zero = Number(container.querySelector('line')?.getAttribute('y1'))
  const heights = Array.from(container.querySelectorAll('circle'), (point) =>
    Number(point.getAttribute('cy')),
  )

  expect(heights).toHaveLength(2)
  expect(heights[0]).toBeLessThan(zero)
  expect(heights[1]).toBeGreaterThan(zero)
})

test('shows the values, and says when a month has none', () => {
  render(<CashFlowChart label="Cash flow" data={data} />)
  const chart = screen.getByRole('group', { name: 'Cash flow' })

  fireEvent.pointerMove(chart, { clientX: 400 })
  expect(chart).toHaveTextContent(
    /March 2026\s*1,000\s€ Income\s*1,500\s€ Expenses\s*-500\s€ Difference/,
  )

  fireEvent.pointerMove(chart, { clientX: 10 })
  expect(chart).toHaveTextContent('January 2026No data')
})

test('names the colours', () => {
  render(<CashFlowChart label="Cash flow" data={data} />)

  expect(
    screen.getAllByRole('listitem').map((item) => item.textContent),
  ).toEqual(['Income', 'Expenses', 'Difference'])
})
