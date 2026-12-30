import { useQuery } from '@tanstack/react-query'
import { overviewQuery } from '../api/queries.ts'
import { Card } from '../components/Card.tsx'
import { Loaded } from '../components/Loaded.tsx'
import { Page } from '../components/Page.tsx'
import { PeriodPicker } from '../period/PeriodPicker.tsx'
import { usePeriod } from '../period/usePeriod.ts'
import { FirstVisit } from './FirstVisit.tsx'
import { BudgetTable } from './overview/BudgetTable.tsx'
import { ExpensesCard } from './overview/ExpensesCard.tsx'
import { SavingsCard } from './overview/SavingsCard.tsx'
import styles from './Overview.module.css'

/** Savings, expenses and the budget of a period. */
export function Overview() {
  const [period] = usePeriod()
  const query = useQuery(overviewQuery(period))

  return (
    <Page title="Overview">
      <FirstVisit>
        <PeriodPicker
          days={query.isPlaceholderData ? undefined : query.data?.period}
        />
        <Loaded query={query} className={styles.cards}>
          {(overview) => (
            <>
              <SavingsCard overview={overview} />
              <ExpensesCard overview={overview} />
              <Card title="Budget, in €" className={styles.wide}>
                <BudgetTable
                  budget={overview.budget}
                  period={overview.period}
                />
              </Card>
            </>
          )}
        </Loaded>
      </FirstVisit>
    </Page>
  )
}
