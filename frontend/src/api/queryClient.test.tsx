import { useMutation, useQuery } from '@tanstack/react-query'
import { fireEvent, screen, waitFor } from '@testing-library/react'
import { expect, test } from 'vitest'
import { settings } from '../test/answers.ts'
import { answer, refuse } from '../test/fakeApi.ts'
import { renderApp } from '../test/renderApp.tsx'
import { api, load } from './client.ts'

function RunwayMonths() {
  const { data, error } = useQuery({
    queryKey: ['settings'],
    queryFn: ({ signal }) => load(api.GET('/api/v1/settings', { signal })),
  })
  const change = useMutation({
    mutationFn: () => load(api.PUT('/api/v1/settings', { body: settings })),
  })
  return (
    <>
      <p>{error ? error.message : (data?.runway_months ?? 'Loading')}</p>
      <button onClick={() => change.mutate()}>Save</button>
    </>
  )
}

test('a change loads the data again', async () => {
  answer('get', '/api/v1/settings', settings)
  answer('put', '/api/v1/settings', settings)
  renderApp(<RunwayMonths />)
  expect(await screen.findByText('3')).toBeInTheDocument()

  answer('get', '/api/v1/settings', { ...settings, runway_months: 9 })
  fireEvent.click(screen.getByRole('button', { name: 'Save' }))

  expect(await screen.findByText('9')).toBeInTheDocument()
})

test('a failed change loads the data again too', async () => {
  const requests = answer('get', '/api/v1/settings', settings)
  refuse('put', '/api/v1/settings', 500)
  renderApp(<RunwayMonths />)
  await screen.findByText('3')

  fireEvent.click(screen.getByRole('button', { name: 'Save' }))

  await waitFor(() => expect(requests).toHaveLength(2))
})

test.each([
  [403, 1],
  [502, 3],
])('sends a request with the answer %i %i times', async (status, times) => {
  const requests = refuse('get', '/api/v1/settings', status, 'It failed.')
  renderApp(<RunwayMonths />)

  expect(await screen.findByText('It failed.')).toBeInTheDocument()
  expect(requests).toHaveLength(times)
})
