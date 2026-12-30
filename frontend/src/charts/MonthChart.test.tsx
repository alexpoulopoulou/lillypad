import { render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { makeMonths } from '../test/months.ts'
import { MonthChart } from './MonthChart.tsx'

function renderChart(amounts: (number | null)[]) {
  render(
    <MonthChart
      label="Example"
      months={makeMonths(amounts.length)}
      amounts={amounts}
      height={124}
      top={0}
    >
      {({ x, y }) =>
        amounts.map(
          (amount, index) =>
            amount !== null && (
              <circle
                key={index}
                data-testid="mark"
                cx={x(index)}
                cy={y(amount)}
              />
            ),
        )
      }
    </MonthChart>,
  )
}

const heights = () =>
  screen.getAllByTestId('mark').map((mark) => Number(mark.getAttribute('cy')))

test('shows the months, also those without data', () => {
  renderChart([100, null, 50])

  expect(screen.getByRole('img', { name: 'Example' })).toHaveTextContent(
    'JanFebMar',
  )
  expect(heights()).toEqual([0, 50])
})

test('keeps only negative amounts below zero', () => {
  renderChart([-100, -50])

  expect(heights()).toEqual([100, 50])
})

test('adds the year when there is more than one', () => {
  renderChart(Array<number>(13).fill(1))

  expect(screen.getByText('Jan 27')).toBeInTheDocument()
})

test.each([[[]], [[null, null]]])('says when there is no data', (amounts) => {
  renderChart(amounts)

  expect(screen.getByText('No data yet.')).toBeInTheDocument()
  expect(screen.queryByRole('img')).not.toBeInTheDocument()
})
