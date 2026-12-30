import { expect, test } from 'vitest'
import { api, load } from '../api/client.ts'
import { settings } from './answers.ts'
import { answer, refuse, resetFakeApi } from './fakeApi.ts'

test('answers a request of the API client', async () => {
  const requests = answer('get', '/api/v1/settings', settings)

  expect(await load(api.GET('/api/v1/settings'))).toEqual(settings)
  expect(requests).toHaveLength(1)
})

test('answers a path with an ID, and keeps what was sent', async () => {
  const requests = answer('delete', '/api/v1/rules/{rule_id}', undefined)

  const params = { path: { rule_id: 'one' } }
  await load(api.DELETE('/api/v1/rules/{rule_id}', { params }))

  expect(requests[0].url).toMatch(/\/rules\/one$/)
})

test('refuses a request', async () => {
  refuse('put', '/api/v1/settings', 422, 'Not valid.', [
    { field: 'body.runway_months', message: 'Too small' },
  ])

  await expect(
    load(api.PUT('/api/v1/settings', { body: settings })),
  ).rejects.toMatchObject({
    status: 422,
    fields: { runway_months: 'Too small' },
  })
})

test('a request that nobody expects fails the test', async () => {
  await expect(load(api.GET('/api/v1/settings'))).rejects.toThrow()

  // The setup calls this after every test.
  expect(resetFakeApi).toThrow('GET http://localhost:3000/api/v1/settings')
})
