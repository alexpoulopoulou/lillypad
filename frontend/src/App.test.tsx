import { fireEvent, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { App } from './App.tsx'
import { renderApp } from './test/renderApp.tsx'

test.each([
  ['/', 'Overview'],
  ['/insights', 'Insights'],
  ['/balances', 'Balances'],
  ['/transactions', 'Transactions'],
  ['/settings', 'Settings'],
  ['/unknown', 'Page not found'],
])('%s opens %s', (path, title) => {
  renderApp(<App />, path)

  expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(title)
  expect(document.title).toBe(`${title} · Lillypad`)
})

test('an unknown address leads back to Overview', () => {
  renderApp(<App />, '/unknown')

  fireEvent.click(screen.getByRole('link', { name: 'Go to Overview' }))

  expect(screen.getByRole('heading', { name: 'Overview' })).toBeInTheDocument()
  expect(document.title).toBe('Overview · Lillypad')
})
