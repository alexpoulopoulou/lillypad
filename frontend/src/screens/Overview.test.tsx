import { fireEvent, screen } from '@testing-library/react'
import { beforeEach, expect, test } from 'vitest'
import { balances, overview } from '../test/answers.ts'
import { answer, refuse } from '../test/fakeApi.ts'
import { renderApp } from '../test/renderApp.tsx'
import { Overview } from './Overview.tsx'

beforeEach(() => {
  answer('get', '/api/v1/balances', balances)
})

const queryOf = (request: Request) => new URL(request.url).search

test('loads the chosen period', async () => {
  const requests = answer('get', '/api/v1/overview', overview)
  renderApp(<Overview />)

  expect(screen.getByText('Loading…')).toBeInTheDocument()
  expect(await screen.findByText(/^1\s–\s31 Dec 2026$/)).toBeInTheDocument()
  expect(queryOf(requests[0])).toBe('?period=this_month')

  const lastMonth = { first_day: '2026-11-01', last_day: '2026-11-30' }
  const next = answer('get', '/api/v1/overview', {
    ...overview,
    period: { ...lastMonth, is_one_month: true },
  })
  fireEvent.click(screen.getByRole('button', { name: /This month$/ }))
  fireEvent.click(screen.getByRole('button', { name: 'Last month' }))

  // The old amounts stay, but not the old days.
  expect(screen.queryByText('Loading…')).not.toBeInTheDocument()
  expect(screen.queryByText(/31 Dec/)).not.toBeInTheDocument()
  expect(await screen.findByText(/^1\s–\s30 Nov 2026$/)).toBeInTheDocument()
  expect(queryOf(next[0])).toBe('?period=last_month')
})

test('asks for a custom period', async () => {
  const requests = answer('get', '/api/v1/overview', overview)
  renderApp(<Overview />, '/?from=2026-12-01&to=2026-12-31')

  await screen.findByText(/31 Dec/)

  expect(queryOf(requests[0])).toBe('?from=2026-12-01&to=2026-12-31')
})

test('can try again after an error', async () => {
  refuse('get', '/api/v1/overview', 422, 'It failed.')
  renderApp(<Overview />)
  expect(await screen.findByRole('alert')).toHaveTextContent('It failed.')

  answer('get', '/api/v1/overview', overview)
  fireEvent.click(screen.getByRole('button', { name: 'Try again' }))

  expect(await screen.findByText(/31 Dec/)).toBeInTheDocument()
})
