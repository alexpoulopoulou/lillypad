import { useSearchParams } from 'react-router'
import { type Period, readPeriod } from './period.ts'

/** The period in the address, which Overview and Insights share. */
export function usePeriod(): [Period, (period: Period) => void] {
  const [params, setParams] = useSearchParams()
  return [readPeriod(params), (period) => setParams({ ...period })]
}
