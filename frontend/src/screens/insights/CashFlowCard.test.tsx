import { fireEvent, render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { insights } from '../../test/answers.ts'
import { CashFlowCard } from './CashFlowCard.tsx'

test('leaves out months before tracking began', () => {
  const { container } = render(<CashFlowCard insights={insights} />)

  expect(
    screen.getByRole('heading', { name: 'Monthly cash flow, 2026' }),
  ).toBeInTheDocument()
  // October, November and December.
  expect(container.querySelectorAll('circle')).toHaveLength(3)

  const chart = screen.getByRole('group', { name: 'Cash flow' })
  fireEvent.keyDown(chart, { key: 'Home' })
  expect(chart).toHaveTextContent('January 2026No data')
})

test('leaves out months that have not started', () => {
  const wealth = insights.wealth.slice(0, 2)
  const { container } = render(
    <CashFlowCard insights={{ ...insights, wealth }} />,
  )

  expect(container.querySelectorAll('circle')).toHaveLength(2)
})
