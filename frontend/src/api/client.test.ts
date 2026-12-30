import { afterEach, expect, test, vi } from 'vitest'
import { api, load } from './client.ts'
import { ApiError, ConnectionError } from './errors.ts'

const values = {
  income_tax_rate_bp: 1000,
  tax_prepayment_rate_bp: 5000,
  runway_months: 3,
  month_start_day: 1,
}

function answerWith(answer: () => Promise<Response>) {
  const fetch = vi.fn<(request: Request) => Promise<Response>>(answer)
  vi.stubGlobal('fetch', fetch)
  return fetch
}

afterEach(() => {
  vi.unstubAllGlobals()
})

test('reads data', async () => {
  const fetch = answerWith(async () => Response.json(values))

  expect(await load(api.GET('/api/v1/settings'))).toEqual(values)
  expect(fetch.mock.calls[0][0].url).toBe(
    `${window.location.origin}/api/v1/settings`,
  )
})

test('changes data', async () => {
  const fetch = answerWith(async () => Response.json(values))

  await load(api.PUT('/api/v1/settings', { body: values }))

  const [request] = fetch.mock.calls[0]
  expect(request.method).toBe('PUT')
  expect(await request.json()).toEqual(values)
})

test('accepts an answer without a body', async () => {
  answerWith(async () => new Response(null, { status: 204 }))

  const params = { path: { rule_id: 'one' } }
  await load(api.DELETE('/api/v1/rules/{rule_id}', { params }))
})

test('says which field was refused', async () => {
  const errors = [{ field: 'body.runway_months', message: 'Too small' }]
  answerWith(async () =>
    Response.json({ detail: 'Not valid.', errors }, { status: 422 }),
  )

  const error = await load(api.PUT('/api/v1/settings', { body: values })).catch(
    (reason: unknown) => reason,
  )

  expect(error).toBeInstanceOf(ApiError)
  expect(error).toMatchObject({
    status: 422,
    message: 'Not valid.',
    fields: { runway_months: 'Too small' },
  })
})

test.each([
  ['nothing', null],
  ['HTML', '<h1>Bad gateway</h1>'],
  ['other JSON', '{"detail": [1]}'],
])('understands an error with %s as its body', async (_, body) => {
  answerWith(async () => new Response(body, { status: 502 }))

  await expect(load(api.GET('/api/v1/settings'))).rejects.toMatchObject({
    name: 'ApiError',
    status: 502,
    message: 'Something went wrong. Please try again.',
    fields: {},
  })
})

test('says when the connection is lost', async () => {
  answerWith(async () => {
    throw new TypeError('Failed to fetch')
  })

  await expect(load(api.GET('/api/v1/settings'))).rejects.toBeInstanceOf(
    ConnectionError,
  )
})

test('a cancelled request is not a lost connection', async () => {
  answerWith(async () => {
    throw new DOMException('Cancelled', 'AbortError')
  })

  await expect(load(api.GET('/api/v1/settings'))).rejects.toMatchObject({
    name: 'AbortError',
  })
})
