import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { expect, test } from 'vitest'
import { App } from './App.tsx'

function open(path: string) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  )
}

test.each([
  ['/', 'Overview'],
  ['/insights', 'Insights'],
  ['/balances', 'Balances'],
  ['/transactions', 'Transactions'],
  ['/settings', 'Settings'],
  ['/unknown', 'Page not found'],
])('%s opens %s', (path, title) => {
  open(path)

  expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(title)
  expect(document.title).toBe(`${title} · Lillypad`)
})

test('an unknown address leads back to Overview', () => {
  open('/unknown')

  fireEvent.click(screen.getByRole('link', { name: 'Go to Overview' }))

  expect(screen.getByRole('heading', { name: 'Overview' })).toBeInTheDocument()
  expect(document.title).toBe('Overview · Lillypad')
})
