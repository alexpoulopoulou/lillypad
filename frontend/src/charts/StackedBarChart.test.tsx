import { fireEvent, render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { makeMonths } from '../test/months.ts'
import { StackedBarChart } from './StackedBarChart.tsx'

const series = [
  { id: 'fixed', label: 'Fixed', color: 'black' },
  { id: 'variable', label: 'Variable', color: 'orange' },
] as const

const [january, february, march] = makeMonths(3)

const data = [
  { month: january, fixed: 100000, variable: 50000 },
  // A refund was larger than what was spent.
  { month: february, fixed: 100000, variable: -20000 },
  { month: march, fixed: null, variable: null },
]

test('writes the total above each bar', () => {
  render(<StackedBarChart label="Expenses" data={data} series={series} />)

  expect(screen.getByText('1.5k')).toBeInTheDocument()
  expect(screen.getByText('800')).toBeInTheDocument()
  expect(screen.queryByText('0')).not.toBeInTheDocument()
})

test('shows the parts and the total of a month', () => {
  render(<StackedBarChart label="Expenses" data={data} series={series} />)
  const chart = screen.getByRole('group', { name: 'Expenses' })

  fireEvent.pointerMove(chart, { clientX: 200 })
  expect(chart).toHaveTextContent(
    /February 2026\s*1,000\s€ Fixed\s*-200\s€ Variable\s*800\s€ Total/,
  )

  fireEvent.pointerMove(chart, { clientX: 400 })
  expect(chart).toHaveTextContent('March 2026No data')
})

test('hangs a negative part below zero', () => {
  const { container } = render(
    <StackedBarChart label="Expenses" data={data} series={series} />,
  )
  const zero = container.querySelector('line')?.getAttribute('y1')

  const refund = container.querySelectorAll('[fill="orange"]')[1]
  // It starts at zero and ends at the lowest point of the chart.
  expect(refund.getAttribute('d')).toMatch(new RegExp(`^M[\\d.]+,${zero}V148Q`))
})

test('counts only the parts that are on', () => {
  render(<StackedBarChart label="Expenses" data={data} series={series} />)
  const toggle = (name: string) =>
    fireEvent.click(screen.getByRole('button', { name }))

  toggle('Variable')
  expect(screen.getAllByText('1k')).toHaveLength(2)
  expect(
    screen.queryByRole('columnheader', { name: 'Variable', hidden: true }),
  ).not.toBeInTheDocument()

  toggle('Fixed')
  expect(screen.getByText('Choose at least one.')).toBeInTheDocument()

  toggle('Variable')
  expect(screen.getByText('500')).toBeInTheDocument()
  expect(screen.getByText('-200')).toBeInTheDocument()
})
