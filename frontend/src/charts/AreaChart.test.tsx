import { render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { makeMonths } from '../test/months.ts'
import { AreaChart } from './AreaChart.tsx'

function renderChart(totals: (number | null)[]) {
  const months = makeMonths(totals.length)
  const { container } = render(
    <AreaChart
      label="Wealth"
      data={totals.map((total, index) => ({ month: months[index], total }))}
    />,
  )
  return {
    line: container.querySelectorAll('svg path')[1].getAttribute('d'),
    mark: container.querySelector('svg circle')?.getAttribute('cx'),
    amount: container.querySelector('svg text')?.textContent,
  }
}

test('marks the last month with its amount', () => {
  const { line, mark, amount } = renderChart([10000, 20000, 15050])

  // Three points, each in the middle of its month.
  expect(line).toMatch(/^M80,[\d.]+L240,[\d.]+L400,[\d.]+$/)
  expect(mark).toBe('400')
  expect(amount).toMatch(/^150.50\s€$/)
})

test('shows a single month', () => {
  const { mark, amount } = renderChart([10000])

  expect(mark).toBe('240')
  expect(amount).toMatch(/^100\s€$/)
})

test('leaves a gap for months without data', () => {
  const { line, mark, amount } = renderChart([10000, null, 20000, null])

  // Two separate lines, and the mark is on the last month with data.
  expect(line?.match(/M/g)).toHaveLength(2)
  expect(mark).toBe('300')
  expect(amount).toMatch(/^200\s€$/)
})

test('says when there is no data at all', () => {
  render(<AreaChart label="Wealth" data={[]} />)

  expect(screen.getByText('No data yet.')).toBeInTheDocument()
})
