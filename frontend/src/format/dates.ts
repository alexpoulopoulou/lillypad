import type { Schema } from '../api/types.ts'

/** A day as the API gives it, such as `2026-12-10`. It has no time zone. */
export type Day = string

export type Month = Pick<Schema<'MonthInfo'>, 'year' | 'number'>

// A day has no time, so UTC on both sides gives the same day everywhere.
const day = makeFormat({ day: 'numeric', month: 'short', year: 'numeric' })
const shortDay = makeFormat({ day: 'numeric', month: 'short' })
const longMonth = makeFormat({ month: 'long', year: 'numeric' })
const shortMonth = makeFormat({ month: 'short' })

const athensDay = new Intl.DateTimeFormat('en-GB', {
  dateStyle: 'medium',
  timeZone: 'Europe/Athens',
})
const athensTime = new Intl.DateTimeFormat('en-GB', {
  dateStyle: 'medium',
  timeStyle: 'short',
  timeZone: 'Europe/Athens',
})

function makeFormat(options: Intl.DateTimeFormatOptions) {
  return new Intl.DateTimeFormat('en-GB', { ...options, timeZone: 'UTC' })
}

/** `10 Dec 2026` */
export function formatDay(value: Day): string {
  return day.format(new Date(value))
}

/** `10 Dec`, where the year is clear. */
export function formatShortDay(value: Day): string {
  return shortDay.format(new Date(value))
}

/** `10 Dec 2026 – 9 Jan 2027`. The two days share what is the same. */
export function formatPeriod(first: Day, last: Day): string {
  return day.formatRange(new Date(first), new Date(last))
}

// A month has the name of the month it starts in, also when it starts later
// than its first day. The API already gives it that number.
function toDate({ year, number }: Month): Date {
  return new Date(Date.UTC(year, number - 1))
}

/** `December 2026` */
export function formatLongMonth(month: Month): string {
  return longMonth.format(toDate(month))
}

/** `Dec`. Always three letters, although British English has "Sept". */
export function formatShortMonth(month: Month): string {
  return shortMonth.format(toDate(month)).slice(0, 3)
}

/** `Dec 26`, for a chart of more than one year. */
export function formatMonthAndYear(month: Month): string {
  return `${formatShortMonth(month)} ${String(month.year).slice(-2)}`
}

/** The day in Athens of a time: `27 Dec 2026` */
export function formatDayOfTime(time: string): string {
  return athensDay.format(new Date(time))
}

/** A time in Athens: `27 Dec 2026, 12:05` */
export function formatTime(time: string): string {
  return athensTime.format(new Date(time))
}

/**
 * Tells if a text is a day that the backend accepts. It refuses other years,
 * which are typing mistakes.
 */
export function isDay(text: string | null): text is Day {
  if (!text || !/^20\d\d-\d\d-\d\d$/.test(text)) return false
  const date = new Date(text)
  // JavaScript reads 30 February as a day in March.
  return !isNaN(date.getTime()) && date.toISOString().startsWith(text)
}

/** The day that it is now in Athens. */
export function getToday(now = new Date()): Day {
  // Swedish writes a day like the API does: `2026-12-10`.
  return new Intl.DateTimeFormat('sv-SE', { timeZone: 'Europe/Athens' }).format(
    now,
  )
}
