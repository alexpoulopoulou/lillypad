import { queryOptions } from '@tanstack/react-query'
import { api, load } from './client.ts'

// What the screens load. Two screens with the same key share the data.

export const settingsQuery = queryOptions({
  queryKey: ['settings'],
  queryFn: ({ signal }) => load(api.GET('/api/v1/settings', { signal })),
})
