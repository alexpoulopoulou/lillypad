import { expect, test } from 'vitest'
import { readPeriod } from './period.ts'

const thisMonth = { period: 'this_month' }

test.each([
  ['', thisMonth],
  ['period=last_month', { period: 'last_month' }],
  ['period=year_to_date', { period: 'year_to_date' }],
  ['from=2026-01-10&to=2026-02-09', { from: '2026-01-10', to: '2026-02-09' }],
  ['from=2026-01-10&to=2026-01-10', { from: '2026-01-10', to: '2026-01-10' }],
  // Not valid.
  ['period=next_month', thisMonth],
  ['from=2026-01-10', thisMonth],
  ['from=2026-02-09&to=2026-01-10', thisMonth],
  ['from=2026-02-01&to=2026-02-30', thisMonth],
  ['from=1999-01-01&to=2026-01-01', thisMonth],
  ['from=yesterday&to=today', thisMonth],
])('reads "%s"', (query, period) => {
  expect(readPeriod(new URLSearchParams(query))).toEqual(period)
})
