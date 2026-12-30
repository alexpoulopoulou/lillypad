import type { Schema } from '../../api/types.ts'
import { type Day, isDay } from '../../format/dates.ts'

/** Which transactions to show. The API has the same parameters. */
export type Filters = {
  category_id?: string
  account_id?: string
  scope?: Schema<'Scope'>
  from?: Day
  to?: Day
  /** Only the ones that need a category. It rules out `category_id`. */
  uncategorised?: true
}

const ID = /^[\da-f]{8}(-[\da-f]{4}){3}-[\da-f]{12}$/i

/** Reads the filters of an address. One that isn't valid is off. */
export function readFilters(params: URLSearchParams): Filters {
  const filters: Filters = {}
  const category = params.get('category_id')
  if (params.get('uncategorised') === 'true') filters.uncategorised = true
  else if (category && ID.test(category)) filters.category_id = category
  const account = params.get('account_id')
  if (account && ID.test(account)) filters.account_id = account
  const scope = params.get('scope')
  if (scope === 'business' || scope === 'private') filters.scope = scope
  const from = params.get('from')
  const to = params.get('to')
  if (isDay(from)) filters.from = from
  if (isDay(to) && !(filters.from && to < filters.from)) filters.to = to
  return filters
}

/** Makes the part of an address with the filters that are on. */
export function writeFilters(filters: Filters): URLSearchParams {
  const params = new URLSearchParams()
  for (const [name, value] of Object.entries(filters)) {
    if (value) params.set(name, String(value))
  }
  return params
}
