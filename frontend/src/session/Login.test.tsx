import { screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { App } from '../App.tsx'
import { renderApp } from '../test/renderApp.tsx'

test('leads to Google, and has no navigation', () => {
  renderApp(<App />, '/login')

  expect(
    screen.getByRole('link', { name: 'Sign in with Google' }),
  ).toHaveAttribute('href', '/api/v1/auth/login')
  expect(screen.queryByRole('navigation')).not.toBeInTheDocument()
  expect(document.title).toBe('Sign in · Lillypad')
})

test.each([
  ['denied', 'This Google account can’t open Lillypad. Try another one.'],
  ['cancelled', 'You cancelled signing in.'],
])('explains the error %s', (code, message) => {
  renderApp(<App />, `/login?error=${code}`)

  expect(screen.getByRole('alert')).toHaveTextContent(message)
})

test.each(['', '?error=', '?error=Call+this+number'])(
  'shows no error for "%s"',
  (query) => {
    renderApp(<App />, `/login${query}`)

    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  },
)
