import { useSearchParams } from 'react-router'
import { type Filters, readFilters, writeFilters } from './filters.ts'

/** The filters in the address, so they survive a reload and can be linked. */
export function useFilters(): [Filters, (filters: Filters) => void] {
  const [params, setParams] = useSearchParams()
  return [readFilters(params), (filters) => setParams(writeFilters(filters))]
}
