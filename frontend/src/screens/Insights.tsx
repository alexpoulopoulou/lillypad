import { useQuery } from '@tanstack/react-query'
import { insightsQuery } from '../api/queries.ts'
import { Loaded } from '../components/Loaded.tsx'
import { Page } from '../components/Page.tsx'
import { PeriodPicker } from '../period/PeriodPicker.tsx'
import { usePeriod } from '../period/usePeriod.ts'
import styles from './Insights.module.css'

/** How the money develops, and where it goes. */
export function Insights() {
  const [period] = usePeriod()
  const query = useQuery(insightsQuery(period))

  return (
    <Page title="Insights">
      <PeriodPicker
        days={query.isPlaceholderData ? undefined : query.data?.period}
      />
      <Loaded query={query} className={styles.cards}>
        {() => null}
      </Loaded>
    </Page>
  )
}
