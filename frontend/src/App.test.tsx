import { fireEvent, screen, within } from '@testing-library/react'
import { beforeEach, expect, test } from 'vitest'
import { App } from './App.tsx'
import {
  balances,
  categories,
  insights,
  overview,
  settings,
  transactions,
} from './test/answers.ts'
import { answer } from './test/fakeApi.ts'
import { renderApp } from './test/renderApp.tsx'

beforeEach(() => {
  answer('get', '/api/v1/settings', settings)
  answer('get', '/api/v1/overview', overview)
  answer('get', '/api/v1/insights', insights)
  answer('get', '/api/v1/balances', balances)
  answer('get', '/api/v1/categories', categories)
  answer('get', '/api/v1/categories/planned-vat', [])
  answer('get', '/api/v1/category-groups', [])
  answer('get', '/api/v1/transactions', transactions)
  answer('get', '/api/v1/rules', [])
  answer('get', '/api/v1/user', { email: 'me@example.com' })
})

test.each([
  ['/', 'Overview'],
  ['/insights', 'Insights'],
  ['/balances', 'Balances'],
  ['/transactions', 'Transactions'],
  ['/transactions/review', 'Review'],
  ['/settings', 'Settings'],
  ['/settings/accounts', 'Bank accounts'],
  ['/settings/categories', 'Categories'],
  ['/settings/budget', 'Budget'],
  ['/settings/rules', 'Rules'],
  ['/settings/figures', 'Figures'],
  ['/settings/account', 'Account and data'],
  ['/unknown', 'Page not found'],
])('%s opens %s', async (path, title) => {
  renderApp(<App />, path)

  expect(await screen.findByRole('heading', { level: 1 })).toHaveTextContent(
    title,
  )
  expect(document.title).toBe(`${title} · Lillypad`)
})

test('an unknown address leads back to Overview', async () => {
  renderApp(<App />, '/unknown')

  fireEvent.click(await screen.findByRole('link', { name: 'Go to Overview' }))

  expect(screen.getByRole('heading', { name: 'Overview' })).toBeInTheDocument()
  expect(document.title).toBe('Overview · Lillypad')
})

test('the navigation opens every screen, and marks the current one', async () => {
  renderApp(<App />)
  const nav = within(await screen.findByRole('navigation', { name: 'Screens' }))
  const titles = [
    'Insights',
    'Balances',
    'Transactions',
    'Settings',
    'Overview',
  ]

  for (const title of titles) {
    document.documentElement.scrollTop = 500
    fireEvent.click(nav.getByRole('link', { name: title }))

    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(title)
    expect(document.documentElement.scrollTop).toBe(0)
    expect(nav.getByRole('link', { current: 'page' })).toHaveTextContent(title)
  }
})

test('the logo leads to Overview', async () => {
  renderApp(<App />, '/balances')

  fireEvent.click(await screen.findByRole('link', { name: 'Lillypad' }))

  expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
    'Overview',
  )
})

test('Overview and Insights share the period', async () => {
  renderApp(<App />, '/?period=last_month')
  const nav = within(await screen.findByRole('navigation', { name: 'Screens' }))
  const address = (name: string) =>
    nav.getByRole('link', { name }).getAttribute('href')

  expect(address('Insights')).toBe('/insights?period=last_month')
  expect(address('Transactions')).toBe('/transactions')

  fireEvent.click(nav.getByRole('link', { name: 'Balances' }))
  expect(address('Insights')).toBe('/insights')
})

test('Settings leads to its parts, and back', async () => {
  renderApp(<App />, '/settings')

  fireEvent.click(await screen.findByRole('link', { name: /^Budget/ }))
  expect(screen.getByRole('heading', { name: 'Budget' })).toBeInTheDocument()
  // It is still a part of this screen.
  const nav = within(screen.getByRole('navigation', { name: 'Screens' }))
  expect(nav.getByRole('link', { current: 'page' })).toHaveTextContent(
    'Settings',
  )

  fireEvent.click(screen.getByRole('link', { name: 'All settings' }))
  expect(screen.getByRole('heading', { name: 'Settings' })).toBeInTheDocument()
})
