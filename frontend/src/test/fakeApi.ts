import { http, HttpResponse } from 'msw/http'
import { setupServer } from 'msw/node'
import type { paths } from '../api/schema'
import type { Schema } from '../api/types.ts'

type Method = 'get' | 'post' | 'put' | 'patch' | 'delete'
type Json<Body> = { content: { 'application/json': Body } }

/** What a route answers when it works, or `undefined` for an empty answer. */
type Success<Route> = Route extends { responses: { 200: Json<infer Body> } }
  ? Body
  : Route extends { responses: { 201: Json<infer Body> } }
    ? Body
    : undefined

const unexpected: string[] = []
const server = setupServer(
  // Only reached by a request that no test gave an answer for.
  http.all('*', ({ request }) => {
    unexpected.push(`${request.method} ${request.url}`)
    return HttpResponse.error()
  }),
)

export function startFakeApi() {
  server.listen()
}

/** Forgets the answers, and fails if a request had none. */
export function resetFakeApi() {
  server.resetHandlers()
  const requests = unexpected.splice(0)
  if (requests.length > 0) {
    throw new Error(`Requests without an answer: ${requests.join(', ')}`)
  }
}

export function stopFakeApi() {
  server.close()
}

/**
 * Makes a route answer with this body until the end of the test.
 *
 * Returns the requests to the route, in a list that grows.
 */
export function answer<M extends Method, Path extends keyof paths>(
  method: M,
  path: Path,
  body: Success<paths[Path][M]>,
): Request[] {
  return handle(method, path, () =>
    body === undefined
      ? new HttpResponse(null, { status: 204 })
      : HttpResponse.json(body as object | null),
  )
}

/** Makes a route refuse every request until the end of the test. */
export function refuse(
  method: Method,
  path: keyof paths,
  status: number,
  detail = 'Refused.',
  errors: Schema<'FieldError'>[] = [],
): Request[] {
  const body: Schema<'ErrorResponse'> = { detail, errors }
  return handle(method, path, () => HttpResponse.json(body, { status }))
}

function handle(method: Method, path: string, respond: () => Response) {
  const requests: Request[] = []
  server.use(
    http[method](
      window.location.origin + path.replace(/\{(\w+)\}/g, ':$1'),
      ({ request }) => {
        requests.push(request.clone())
        return respond()
      },
    ),
  )
  return requests
}
