import { useQuery } from '@tanstack/react-query'
import { overviewQuery } from '../api/queries.ts'
import { Card } from '../components/Card.tsx'
import { Page } from '../components/Page.tsx'
import { LoadError, Loading } from '../components/States.tsx'
import { PeriodPicker } from '../period/PeriodPicker.tsx'
import { usePeriod } from '../period/usePeriod.ts'
import { BudgetTable } from './overview/BudgetTable.tsx'
import { ExpensesCard } from './overview/ExpensesCard.tsx'
import { SavingsCard } from './overview/SavingsCard.tsx'
import styles from './Overview.module.css'

/** Savings, expenses and the budget of a period. */
export function Overview() {
  const [period] = usePeriod()
  const { data, error, isFetching, isPlaceholderData, refetch } = useQuery(
    overviewQuery(period),
  )

  return (
    <Page title="Overview">
      <PeriodPicker days={isPlaceholderData ? undefined : data?.period} />
      {data ? (
        <div className={styles.cards} aria-busy={isPlaceholderData}>
          <SavingsCard overview={data} />
          <ExpensesCard overview={data} />
          <Card title="Budget, in €" className={styles.wide}>
            <BudgetTable budget={data.budget} />
          </Card>
        </div>
      ) : error ? (
        <LoadError
          error={error}
          retrying={isFetching}
          onRetry={() => void refetch()}
        />
      ) : (
        <Loading />
      )}
    </Page>
  )
}
