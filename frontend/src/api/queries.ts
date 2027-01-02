import {
  infiniteQueryOptions,
  keepPreviousData,
  queryOptions,
} from '@tanstack/react-query'
import type { Period } from '../period/period.ts'
import type { Filters } from '../screens/transactions/filters.ts'
import { api, load } from './client.ts'

// What the screens load. Two screens with the same key share the data.

export const settingsQuery = queryOptions({
  queryKey: ['settings'],
  queryFn: ({ signal }) => load(api.GET('/api/v1/settings', { signal })),
})

/** The account that is signed in. */
export const userQuery = queryOptions({
  queryKey: ['user'],
  queryFn: ({ signal }) => load(api.GET('/api/v1/user', { signal })),
})

export const overviewQuery = (period: Period) =>
  queryOptions({
    queryKey: ['overview', period],
    queryFn: ({ signal }) =>
      load(api.GET('/api/v1/overview', { params: { query: period }, signal })),
    // The last period stays on the screen until the new one is there.
    placeholderData: keepPreviousData,
  })

export const insightsQuery = (period: Period) =>
  queryOptions({
    queryKey: ['insights', period],
    queryFn: ({ signal }) =>
      load(api.GET('/api/v1/insights', { params: { query: period }, signal })),
    placeholderData: keepPreviousData,
  })

export const balancesQuery = queryOptions({
  queryKey: ['balances'],
  queryFn: ({ signal }) => load(api.GET('/api/v1/balances', { signal })),
})

export const categoriesQuery = queryOptions({
  queryKey: ['categories'],
  queryFn: ({ signal }) => load(api.GET('/api/v1/categories', { signal })),
})

/** The VAT of the invoices of each month, which is planned too. */
export const plannedVatQuery = queryOptions({
  queryKey: ['categories', 'planned-vat'],
  queryFn: ({ signal }) =>
    load(api.GET('/api/v1/categories/planned-vat', { signal })),
})

/** The broad names that expense categories are under. */
export const groupsQuery = queryOptions({
  queryKey: ['category-groups'],
  queryFn: ({ signal }) => load(api.GET('/api/v1/category-groups', { signal })),
})

export const transactionsQuery = (filters: Filters) =>
  infiniteQueryOptions({
    queryKey: ['transactions', filters],
    queryFn: ({ pageParam, signal }) =>
      load(
        api.GET('/api/v1/transactions', {
          params: { query: { ...filters, offset: pageParam } },
          signal,
        }),
      ),
    initialPageParam: 0,
    getNextPageParam: ({ total }, pages) => {
      const count = pages.reduce((sum, { items }) => sum + items.length, 0)
      return count < total ? count : undefined
    },
    placeholderData: keepPreviousData,
  })

/** The transactions that need a category. */
export const inboxQuery = queryOptions({
  queryKey: ['transactions', 'inbox'],
  queryFn: ({ signal }) =>
    load(
      api.GET('/api/v1/transactions', {
        params: { query: { uncategorised: true, limit: 200 } },
        signal,
      }),
    ),
})

/** The income with VAT to pay, and what the payment already covers. */
export const unpaidVatQuery = (payment_id?: string) =>
  queryOptions({
    queryKey: ['transactions', 'unpaid-vat', payment_id],
    queryFn: ({ signal }) =>
      load(
        api.GET('/api/v1/transactions/unpaid-vat', {
          params: { query: { payment_id } },
          signal,
        }),
      ),
  })

/** How many transactions match the filters. */
export const countQuery = (filters: Filters) =>
  queryOptions({
    queryKey: ['transactions', 'count', filters],
    queryFn: async ({ signal }) => {
      const query = { ...filters, limit: 1 }
      const page = await load(
        api.GET('/api/v1/transactions', { params: { query }, signal }),
      )
      return page.total
    },
  })

/** The budgets that are only for one month. */
/** In the order in which they are tried. */
export const rulesQuery = queryOptions({
  queryKey: ['rules'],
  queryFn: ({ signal }) => load(api.GET('/api/v1/rules', { signal })),
})

/** The banks of a country that can be linked. */
export const banksQuery = (country: string) =>
  queryOptions({
    queryKey: ['banks', country],
    queryFn: ({ signal }) =>
      load(
        api.GET('/api/v1/bank/banks', {
          params: { query: { country } },
          signal,
        }),
      ),
  })
