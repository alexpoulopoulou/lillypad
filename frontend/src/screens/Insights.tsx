import { useQuery } from '@tanstack/react-query'
import { insightsQuery } from '../api/queries.ts'
import { Loaded } from '../components/Loaded.tsx'
import { Page } from '../components/Page.tsx'
import { PeriodPicker } from '../period/PeriodPicker.tsx'
import { usePeriod } from '../period/usePeriod.ts'
import { FirstVisit } from './FirstVisit.tsx'
import { WealthCard } from './insights/WealthCard.tsx'
import { CashFlowCard } from './insights/CashFlowCard.tsx'
import { RunwayCard } from './insights/RunwayCard.tsx'
import { SpendingCard } from './insights/SpendingCard.tsx'
import { ChangesCard } from './insights/ChangesCard.tsx'
import styles from './Insights.module.css'

/** How the money develops, and where it goes. */
export function Insights() {
  const [period] = usePeriod()
  const query = useQuery(insightsQuery(period))

  return (
    <Page title="Insights">
      <FirstVisit>
        <PeriodPicker
          days={query.isPlaceholderData ? undefined : query.data?.period}
        />
        <Loaded query={query} className={styles.cards}>
          {(insights) => (
            <>
              <WealthCard wealth={insights.wealth} className={styles.full} />
              <CashFlowCard insights={insights} className={styles.wide} />
              <RunwayCard runway={insights.runway} />
              <SpendingCard
                spending={insights.spending}
                className={styles.wide}
              />
              <ChangesCard changes={insights.changes} />
            </>
          )}
        </Loaded>
      </FirstVisit>
    </Page>
  )
}
