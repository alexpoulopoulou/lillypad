import { render } from '@testing-library/react'
import { expect, test } from 'vitest'
import { balances } from '../../test/answers.ts'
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
    /^TDaily5,000\s€\+250\s€ since 10 Dec63% of the totalTest Bank · PrivateLast synced 20 Dec 2026, 12:05$/,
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
