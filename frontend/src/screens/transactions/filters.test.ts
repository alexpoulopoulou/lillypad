import { expect, test } from 'vitest'
import { readFilters, writeFilters } from './filters.ts'

const id = '00000000-0000-4000-8000-000000000001'

test.each([
  ['', {}],
  [`category_id=${id}`, { category_id: id }],
  [`account_id=${id}&scope=business`, { account_id: id, scope: 'business' }],
  ['from=2026-12-01', { from: '2026-12-01' }],
  ['to=2026-12-31', { to: '2026-12-31' }],
  [`uncategorised=true&category_id=${id}`, { uncategorised: true }],
  // Not valid.
  ['category_id=books', {}],
  ['account_id=1&scope=both', {}],
  ['from=2026-12-31&to=2026-12-01', { from: '2026-12-31' }],
  ['color=blue', {}],
])('reads "%s"', (query, filters) => {
  expect(readFilters(new URLSearchParams(query))).toEqual(filters)
})

test('writes only the filters that are on', () => {
  expect(writeFilters({ category_id: id }).toString()).toBe(`category_id=${id}`)
  expect(writeFilters({ category_id: undefined }).toString()).toBe('')
})
