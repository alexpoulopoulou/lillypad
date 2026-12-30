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
