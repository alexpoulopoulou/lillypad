import type { Schema } from './types.ts'

const UNKNOWN = 'Something went wrong. Please try again.'

/** The backend refused a request, or failed. The message can be shown. */
export class ApiError extends Error {
  override name = 'ApiError'
  readonly status: number
  /** What is wrong with each field, by its name, such as `monthly_budget`. */
  readonly fields: Readonly<Record<string, string>>

  constructor(status: number, body: unknown) {
    const { detail, errors } = isErrorResponse(body)
      ? body
      : { detail: UNKNOWN, errors: [] }
    super(detail)
    this.status = status
    this.fields = Object.fromEntries(
      errors.map(({ field, message }) => [
        // The backend also says which part of the request has the field.
        field.replace(/^(body|query|path)\./, ''),
        message,
      ]),
    )
  }
}

/** What is wrong with each field, if the backend said so. */
export function fieldErrors(
  error: Error | null,
): Readonly<Partial<Record<string, string>>> {
  return error instanceof ApiError ? error.fields : {}
}

/** There was no answer: the connection is lost, or the backend is off. */
export class ConnectionError extends Error {
  override name = 'ConnectionError'

  constructor() {
    super('No connection to Lillypad. Check your internet and try again.')
  }
}

// A proxy in front of the backend can answer with something else, such as HTML.
function isErrorResponse(body: unknown): body is Schema<'ErrorResponse'> {
  return (
    typeof body === 'object' &&
    body !== null &&
    'detail' in body &&
    typeof body.detail === 'string' &&
    'errors' in body &&
    Array.isArray(body.errors)
  )
}
