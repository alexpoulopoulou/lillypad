import { screen, waitFor } from '@testing-library/react'
import { beforeEach, expect, test } from 'vitest'
import { balances, insights, overview, transactions } from '../test/answers.ts'
import { answer } from '../test/fakeApi.ts'
import { renderApp } from '../test/renderApp.tsx'
import { Balances } from './Balances.tsx'
import { Insights } from './Insights.tsx'
import { Overview } from './Overview.tsx'

const TRANSACTIONS = '/api/v1/transactions'

beforeEach(() => {
  answer('get', '/api/v1/overview', overview)
  answer('get', '/api/v1/insights', insights)
  answer('get', '/api/v1/balances', { ...balances, accounts: [] })
})

const screens = [
  { name: 'Overview', content: <Overview />, card: /^Budget/ },
  { name: 'Insights', content: <Insights />, card: /^Runway/ },
  { name: 'Balances', content: <Balances />, card: /^Total balance/ },
]

test.each(screens)('$name leads to Settings', async ({ content, card }) => {
  answer('get', TRANSACTIONS, { items: [], total: 0 })
  renderApp(content)

  expect(
    await screen.findByRole('link', { name: 'Link a bank' }),
  ).toHaveAttribute('href', '/settings/accounts')
  expect(screen.queryByRole('heading', { name: card })).not.toBeInTheDocument()
})

test.each(screens)(
  '$name keeps the figures of manual transactions',
  async ({ content, card }) => {
    const requests = answer('get', TRANSACTIONS, transactions)
    renderApp(content)

    await waitFor(() => expect(requests).toHaveLength(1))
    expect(
      await screen.findByRole('heading', { name: card }),
    ).toBeInTheDocument()
    expect(
      screen.queryByRole('link', { name: 'Link a bank' }),
    ).not.toBeInTheDocument()
  },
)
