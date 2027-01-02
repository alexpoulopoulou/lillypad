import { fireEvent, screen, waitFor } from '@testing-library/react'
import { useNavigate } from 'react-router'
import { expect, test } from 'vitest'
import { App } from '../App.tsx'
import { balances, settings, transactions } from '../test/answers.ts'
import { answer, refuse } from '../test/fakeApi.ts'
import { renderApp } from '../test/renderApp.tsx'

function BackButton() {
  const navigate = useNavigate()
  return <button onClick={() => void navigate(-1)}>Back</button>
}

const click = (name: string) =>
  fireEvent.click(screen.getByRole('button', { name }))

async function openSettings() {
  answer('get', '/api/v1/settings', settings)
  answer('get', '/api/v1/balances', balances)
  answer('get', '/api/v1/user', { email: 'me@example.com' })
  answer('get', '/api/v1/transactions', transactions)
  const { client } = renderApp(
    <>
      <App />
      <BackButton />
    </>,
    '/balances',
  )
  fireEvent.click(await screen.findByRole('link', { name: 'Settings' }))
  fireEvent.click(screen.getByRole('link', { name: /^Account and data/ }))
  return client
}

test('signs out, and going back shows no screen', async () => {
  const client = await openSettings()
  const requests = answer('post', '/api/v1/auth/logout', undefined)

  refuse('get', '/api/v1/settings', 401)
  click('Sign out')
  await screen.findByRole('link', { name: 'Sign in with Google' })
  expect(requests).toHaveLength(1)
  await waitFor(() => expect(client.getQueryCache().getAll()).toEqual([]))

  click('Back')
  expect(
    screen.queryByRole('heading', { name: 'Balances' }),
  ).not.toBeInTheDocument()
  expect(
    await screen.findByRole('link', { name: 'Sign in with Google' }),
  ).toBeInTheDocument()
})

test('says when signing out failed', async () => {
  await openSettings()
  refuse('post', '/api/v1/auth/logout', 500, 'It failed.')

  click('Sign out')

  expect(await screen.findByRole('alert')).toHaveTextContent('It failed.')
})
