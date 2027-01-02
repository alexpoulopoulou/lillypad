import { render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { balances } from '../../test/answers.ts'
import { renderApp } from '../../test/renderApp.tsx'
import { AccountCard } from './AccountCard.tsx'

const [daily, studio] = balances.accounts

test('shows the balance, how it changed and its share', () => {
  const { container } = render(
    <AccountCard
      account={{ ...daily, share: 0.625 }}
      monthStart="2026-12-10"
    />,
  )

  // The time is the one in Athens.
  expect(container).toHaveTextContent(
    /^TDaily5,000\s€\+250\s€ since 10 Dec63% of the totalLast paymentsCard payment18 Dec-12.50\s€Bakery15 Dec-40.00\s€Test Bank · PrivateLast synced 20 Dec 2026, 12:05$/,
  )
})

test('shows that the balance went down', () => {
  const { container } = render(
    <AccountCard account={{ ...daily, change: -5 }} monthStart="2026-12-10" />,
  )

  expect(container).toHaveTextContent(/-0.05\s€ since/)
})

test('shows an account that was never synced', () => {
  const { container } = render(
    <AccountCard account={studio} monthStart="2026-12-10" />,
  )

  expect(container).toHaveTextContent(
    /^OStudio–Other Bank · BusinessNever synced$/,
  )
})

test('warns when the last sync failed', () => {
  render(
    <AccountCard
      account={{ ...daily, last_sync_error: 'No answer.' }}
      monthStart="2026-12-10"
    />,
  )

  expect(screen.getByRole('button', { name: 'Problem' })).toBeInTheDocument()
  expect(screen.getByRole('tooltip', { hidden: true })).toHaveTextContent(
    'The last sync failed. No answer.',
  )
})

test('leads to Settings when the access ends', () => {
  const consent = {
    status: 'expiring',
    valid_until: '2027-01-05T10:00:00Z',
  } as const
  renderApp(
    <AccountCard account={{ ...daily, consent }} monthStart="2026-12-10" />,
  )

  expect(
    screen.getByRole('link', { name: 'Link the bank again' }),
  ).toHaveAttribute('href', '/settings/accounts')
})

test('says that the balance of a disconnected bank is old', () => {
  renderApp(
    <AccountCard
      account={{ ...daily, consent: null }}
      monthStart="2026-12-10"
    />,
  )

  expect(screen.getByText(/^Not linked, so the balance/)).toBeInTheDocument()
  expect(
    screen.getByRole('link', { name: 'Link the bank again' }),
  ).toBeInTheDocument()
})
