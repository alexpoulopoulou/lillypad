import { keepPreviousData, queryOptions } from '@tanstack/react-query'
import type { Period } from '../period/period.ts'
import { api, load } from './client.ts'

// What the screens load. Two screens with the same key share the data.

export const settingsQuery = queryOptions({
  queryKey: ['settings'],
  queryFn: ({ signal }) => load(api.GET('/api/v1/settings', { signal })),
})

export const overviewQuery = (period: Period) =>
  queryOptions({
    queryKey: ['overview', period],
    queryFn: ({ signal }) =>
      load(api.GET('/api/v1/overview', { params: { query: period }, signal })),
    // The last period stays on the screen until the new one is there.
    placeholderData: keepPreviousData,
  })
