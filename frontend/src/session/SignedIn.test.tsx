import { fireEvent, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { App } from '../App.tsx'
import { settings } from '../test/answers.ts'
import { answer, refuse } from '../test/fakeApi.ts'
import { renderApp } from '../test/renderApp.tsx'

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
  void client.invalidateQueries()

  expect(await screen.findByRole('link', signIn)).toBeInTheDocument()
  expect(client.getQueryCache().getAll()).toEqual([])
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
