import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest'
import {
  formatDay,
  formatDayOfTime,
  formatLongMonth,
  formatMonthAndYear,
  formatPeriod,
  formatShortDay,
  formatShortMonth,
  formatTime,
  getToday,
} from './dates.ts'

const month = { year: 2026, number: 9 }

// The spaces around the dash differ between versions of the browser.
const plain = (text: string) => text.replace(/\s/g, ' ')

describe.each(['Pacific/Kiritimati', 'Europe/Athens', 'Pacific/Pago_Pago'])(
  'on a computer in %s',
  (zone) => {
    beforeEach(() => void vi.stubEnv('TZ', zone))
    afterEach(() => void vi.unstubAllEnvs())

    test('formats a day', () => {
      expect(formatDay('2026-12-10')).toBe('10 Dec 2026')
      expect(formatShortDay('2026-01-01')).toBe('1 Jan')
    })

    test('formats a period', () => {
      expect(plain(formatPeriod('2026-12-10', '2027-01-09'))).toBe(
        '10 Dec 2026 – 9 Jan 2027',
      )
      expect(formatPeriod('2026-12-10', '2026-12-10')).toBe('10 Dec 2026')
    })

    test('formats a month', () => {
      expect(formatLongMonth(month)).toBe('September 2026')
      expect(formatShortMonth(month)).toBe('Sep')
      expect(formatMonthAndYear({ year: 2027, number: 1 })).toBe('Jan 27')
    })

    test('formats a time in Athens', () => {
      // Winter time, then summer time. The first one is on the next day there.
      expect(formatTime('2026-12-27T22:05:00Z')).toBe('28 Dec 2026, 00:05')
      expect(formatTime('2026-07-01T09:05:00Z')).toBe('1 Jul 2026, 12:05')
      expect(formatDayOfTime('2026-12-27T22:05:00Z')).toBe('28 Dec 2026')
    })
  },
)

test('knows the day in Athens', () => {
  expect(getToday(new Date('2026-12-30T21:59:00Z'))).toBe('2026-12-30')
  expect(getToday(new Date('2026-12-30T22:00:00Z'))).toBe('2026-12-31')
})
