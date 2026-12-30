import { fireEvent, render, screen } from '@testing-library/react'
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
      rowsOf={(index) =>
        amounts[index] === null
          ? []
          : [{ value: `${amounts[index]} €`, name: 'Total' }]
      }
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

  expect(screen.getByRole('group', { name: 'Example' })).toHaveTextContent(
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
  expect(screen.queryByRole('group')).not.toBeInTheDocument()
})

// The chart is 480 pixels wide here, so each of three months has 160.
test('shows the values of the month under the mouse', () => {
  renderChart([100, null, 50])
  const chart = screen.getByRole('group', { name: 'Example' })

  fireEvent.pointerMove(chart, { clientX: 10 })
  expect(chart).toHaveTextContent('January 2026100 € Total')

  fireEvent.pointerMove(chart, { clientX: 200 })
  expect(chart).toHaveTextContent('February 2026No data')

  fireEvent.pointerLeave(chart, { pointerType: 'mouse' })
  expect(chart).not.toHaveTextContent('2026')
})

test('keeps the values after a tap, until one somewhere else', () => {
  renderChart([100, null, 50])
  const chart = screen.getByRole('group', { name: 'Example' })

  fireEvent.pointerDown(chart, { clientX: 10, pointerType: 'touch' })
  fireEvent.pointerLeave(chart, { pointerType: 'touch' })
  expect(chart).toHaveTextContent('January 2026')

  fireEvent.pointerDown(document.body)
  expect(chart).not.toHaveTextContent('2026')
})

test('moves between the months with the keyboard', () => {
  renderChart([100, null, 50])
  const chart = screen.getByRole('group', { name: 'Example' })
  const press = (key: string) => fireEvent.keyDown(chart, { key })

  fireEvent.focus(chart)
  expect(chart).toHaveTextContent('March 202650 € Total')

  press('ArrowRight')
  expect(chart).toHaveTextContent('March 2026')
  press('ArrowLeft')
  expect(chart).toHaveTextContent('February 2026')
  press('Home')
  expect(chart).toHaveTextContent('January 2026')

  press('Escape')
  expect(chart).not.toHaveTextContent('2026')
})
