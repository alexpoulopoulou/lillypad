import type { Schema } from '../../api/types.ts'
import { StretchingCat } from '../../cat/StretchingCat.tsx'
import { expenseSeries } from '../../charts/expenseSeries.ts'
import { StackedBarChart } from '../../charts/StackedBarChart.tsx'
import { Card } from '../../components/Card.tsx'
import { formatEuro } from '../../format/money.ts'
import styles from './cards.module.css'
import own from './ExpensesCard.module.css'
import { ScopeSplit } from './ScopeSplit.tsx'

type Props = { overview: Schema<'Overview'> }

export function ExpensesCard({ overview }: Props) {
  const { period, expenses, budget } = overview

  return (
    <Card title={period.is_one_month ? 'Monthly expenses' : 'Expenses'}>
      <p className={styles.amount}>{formatEuro(expenses.total)}</p>
      <p className={styles.note}>{formatEuro(budget.total.planned)} planned</p>
      <div className={own.floor}>
        <StretchingCat className={own.cat} />
        <ScopeSplit amounts={expenses} />
      </div>
      <h3 className={styles.chartTitle}>Expenses, last 12 months</h3>
      <StackedBarChart
        label="Expenses"
        data={overview.expenses_by_month}
        series={expenseSeries}
      />
    </Card>
  )
}
