import createClient from 'openapi-fetch'
import { ApiError, ConnectionError } from './errors.ts'
import type { paths } from './schema'

/** Sends requests to the backend. Wrap each one in `load`. */
export const api = createClient<paths>({
  baseUrl: window.location.origin,
  // Looked up for each request, so a test can replace it.
  fetch: (request) => globalThis.fetch(request),
})

type Answer<Data> = Promise<{
  data?: Data
  error?: unknown
  response: Response
}>

/**
 * Returns the data of an answer: `await load(api.GET('/api/v1/settings'))`.
 *
 * Throws an `ApiError` if the backend refused the request, and a
 * `ConnectionError` if there was no answer.
 */
export async function load<Data>(answer: Answer<Data>): Promise<Data> {
  const { data, error, response } = await answer.catch((reason: unknown) => {
    // This is how `fetch` reports a lost connection. A cancelled request differs.
    throw reason instanceof TypeError ? new ConnectionError() : reason
  })
  if (!response.ok) {
    throw new ApiError(response.status, error)
  }
  return data as Data
}
