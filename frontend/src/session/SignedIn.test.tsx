import { fireEvent, screen, waitFor } from '@testing-library/react'
import { beforeEach, expect, test } from 'vitest'
import { App } from '../App.tsx'
import { balances, settings, transactions } from '../test/answers.ts'
import { answer, refuse } from '../test/fakeApi.ts'
import { renderApp } from '../test/renderApp.tsx'

beforeEach(() => void answer('get', '/api/v1/balances', balances))

const signIn = { name: 'Sign in with Google' }

test('a first visit opens the sign-in page', async () => {
  refuse('get', '/api/v1/settings', 401)
  renderApp(<App />, '/balances')

  expect(await screen.findByRole('link', signIn)).toBeInTheDocument()
})

test('a session that ends opens the sign-in page, and forgets the data', async () => {
  answer('get', '/api/v1/settings', settings)
  const { client } = renderApp(<App />, '/balances')
  await screen.findByRole('heading', { name: 'Balances' })

  refuse('get', '/api/v1/settings', 401)
  refuse('get', '/api/v1/balances', 401)
  void client.invalidateQueries()

  expect(await screen.findByRole('link', signIn)).toBeInTheDocument()
  await waitFor(() => expect(client.getQueryCache().getAll()).toEqual([]))
})

test('another error can be tried again', async () => {
  refuse('get', '/api/v1/settings', 500, 'It failed.')
  renderApp(<App />, '/balances')
  expect(await screen.findByRole('alert')).toHaveTextContent('It failed.')

  answer('get', '/api/v1/settings', settings)
  fireEvent.click(screen.getByRole('button', { name: 'Try again' }))

  expect(
    await screen.findByRole('heading', { name: 'Balances' }),
  ).toBeInTheDocument()
})

test('a refused account opens the sign-in page with the reason', async () => {
  refuse('get', '/api/v1/settings', 403)
  renderApp(<App />, '/balances')

  expect(await screen.findByRole('alert')).toHaveTextContent('Try another one.')
  expect(screen.getByRole('link', signIn)).toBeInTheDocument()
})

test('a change refused as coming from another site is a normal error', async () => {
  answer('get', '/api/v1/settings', settings)
  refuse('post', '/api/v1/auth/logout', 403, 'It came from another site.')
  answer('get', '/api/v1/user', { email: 'me@example.com' })
  answer('get', '/api/v1/transactions', transactions)
  renderApp(<App />, '/settings/account')

  fireEvent.click(await screen.findByRole('button', { name: 'Sign out' }))

  expect(await screen.findByRole('alert')).toHaveTextContent(
    'It came from another site.',
  )
  expect(
    screen.getByRole('heading', { name: 'Account and data' }),
  ).toBeInTheDocument()
})
