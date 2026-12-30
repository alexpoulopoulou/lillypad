import type { Month } from '../format/dates.ts'

/** Months in a row, from January 2026. */
export function makeMonths(count: number): Month[] {
  return Array.from({ length: count }, (_, index) => ({
    year: 2026 + Math.floor(index / 12),
    number: (index % 12) + 1,
  }))
}
