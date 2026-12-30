import type { Schema } from '../api/types.ts'
import type { Day } from '../format/dates.ts'

export type Preset = Schema<'PeriodPreset'>

/** A preset, or the first and the last day. The API has the same parameters. */
export type Period = { period: Preset } | { from: Day; to: Day }

export const presets: { id: Preset; label: string }[] = [
  { id: 'this_month', label: 'This month' },
  { id: 'last_month', label: 'Last month' },
  { id: 'year_to_date', label: 'Year to date' },
]

/** Reads the period of an address. Without a valid one, it is this month. */
export function readPeriod(params: URLSearchParams): Period {
  const preset = presets.find(({ id }) => id === params.get('period'))
  if (preset) return { period: preset.id }
  const from = params.get('from')
  const to = params.get('to')
  if (isDay(from) && isDay(to) && from <= to) return { from, to }
  return { period: 'this_month' }
}

/** The backend refuses other years, which are typing mistakes. */
function isDay(text: string | null): text is Day {
  if (!text || !/^20\d\d-\d\d-\d\d$/.test(text)) return false
  const date = new Date(text)
  // JavaScript reads 30 February as a day in March.
  return !isNaN(date.getTime()) && date.toISOString().startsWith(text)
}
