import { useQuery } from '@tanstack/react-query'
import { settingsQuery } from '../../api/queries.ts'
import { getToday } from '../../format/dates.ts'
import { monthOf } from './budgets.ts'

/** Loads the running month. The settings say on which day a month starts. */
export function useMonth() {
  return useQuery({
    ...settingsQuery,
    select: ({ month_start_day }) => monthOf(getToday(), month_start_day),
  })
}
