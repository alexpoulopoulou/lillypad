import { fireEvent, screen, within } from '@testing-library/react'
import { beforeEach, expect, test } from 'vitest'
import { App } from './App.tsx'
import { settings } from './test/answers.ts'
import { answer } from './test/fakeApi.ts'
import { renderApp } from './test/renderApp.tsx'

beforeEach(() => void answer('get', '/api/v1/settings', settings))

test.each([
  ['/', 'Overview'],
  ['/insights', 'Insights'],
  ['/balances', 'Balances'],
  ['/transactions', 'Transactions'],
  ['/settings', 'Settings'],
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
    fireEvent.click(nav.getByRole('link', { name: title }))

    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(title)
    expect(nav.getByRole('link', { current: 'page' })).toHaveTextContent(title)
  }
})
