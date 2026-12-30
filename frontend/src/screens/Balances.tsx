import { useQuery } from '@tanstack/react-query'
import { balancesQuery } from '../api/queries.ts'
import { Loaded } from '../components/Loaded.tsx'
import { Page } from '../components/Page.tsx'
import { HistoryCard } from './balances/HistoryCard.tsx'
import { TotalCard } from './balances/TotalCard.tsx'
import styles from './Balances.module.css'

/** What is in the accounts today. It has no period. */
export function Balances() {
  const query = useQuery(balancesQuery)

  return (
    <Page title="Balances">
      <Loaded query={query} className={styles.cards}>
        {(balances) => (
          <>
            <TotalCard balances={balances} />
            <HistoryCard history={balances.history} />
          </>
        )}
      </Loaded>
    </Page>
  )
}
