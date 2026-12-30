import { fireEvent, render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { balances } from '../../test/answers.ts'
import { HistoryCard } from './HistoryCard.tsx'

test('shows all accounts, or only one part', () => {
  render(<HistoryCard history={balances.history} />)
  const chart = screen.getByRole('group', { name: 'Balance' })
  fireEvent.focus(chart)
  expect(chart).toHaveTextContent(/December 2026\s*5,000\s€ All/)

  fireEvent.click(screen.getByRole('button', { name: 'Business' }))

  expect(chart).toHaveTextContent(/December 2026\s*2,000\s€ Business/)
  expect(
    screen.getByRole('columnheader', { name: 'Business', hidden: true }),
  ).toBeInTheDocument()
})

test('has no line for months without a balance', () => {
  const { container } = render(<HistoryCard history={balances.history} />)
  const chart = screen.getByRole('group', { name: 'Balance' })

  fireEvent.keyDown(chart, { key: 'Home' })
  expect(chart).toHaveTextContent('January 2026No data')
  // From November to December.
  expect(container.querySelectorAll('svg path')[1].getAttribute('d')).toMatch(
    /^M420,[\d.]+L460,[\d.]+$/,
  )
})
