import { fireEvent, render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { DonutChart } from './DonutChart.tsx'

function renderChart(fixed: number, variable: number) {
  return render(
    <DonutChart
      slices={[
        { id: 'fixed', label: 'Fixed', color: 'black', amount: fixed },
        {
          id: 'variable',
          label: 'Variable',
          color: 'orange',
          amount: variable,
        },
      ]}
    />,
  )
}

const names = () =>
  screen.getAllByRole('img').map((slice) => slice.getAttribute('aria-label'))

test('shows the share and the amount of a slice', () => {
  const { container } = renderChart(75000, 25000)
  expect(screen.getByText(/^1,000\s€$/)).toBeInTheDocument()
  const slice = screen.getByRole('img', { name: /Variable/ })

  fireEvent.pointerEnter(slice)
  expect(container).toHaveTextContent(/Variable\s*25% 250\s€/)
  fireEvent.pointerLeave(slice, { pointerType: 'mouse' })
  expect(container).not.toHaveTextContent('25%')

  fireEvent.focus(slice)
  expect(container).toHaveTextContent('25%')
  fireEvent.blur(slice)
  expect(container).not.toHaveTextContent('25%')
})

test('one slice is the whole ring', () => {
  renderChart(75000, 0)

  expect(names()).toEqual([expect.stringMatching(/^Fixed: 100%, 750\s€$/)])
})

test('a refund has no slice, but counts in the total', () => {
  renderChart(75000, -5000)

  expect(names()).toHaveLength(1)
  expect(screen.getByText(/^700\s€$/)).toBeInTheDocument()
})

test('says when there is nothing to show', () => {
  renderChart(0, -5000)

  expect(
    screen.getByText('Nothing to show in this period.'),
  ).toBeInTheDocument()
})
