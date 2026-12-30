/** Which transactions to show. The API has the same parameters. */
export type Filters = {
  category_id?: string
}

const ID = /^[\da-f]{8}(-[\da-f]{4}){3}-[\da-f]{12}$/i

/** Reads the filters of an address. One that isn't valid is off. */
export function readFilters(params: URLSearchParams): Filters {
  const filters: Filters = {}
  const category = params.get('category_id')
  if (category && ID.test(category)) filters.category_id = category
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
