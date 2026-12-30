import type { Schema } from '../../api/types.ts'
import { StackedBarChart } from '../../charts/StackedBarChart.tsx'
import { Card } from '../../components/Card.tsx'
import { formatEuro } from '../../format/money.ts'
import styles from './cards.module.css'
import { ScopeSplit } from './ScopeSplit.tsx'

const sources = [
  { id: 'employer', label: 'Employer', color: 'var(--color-accent)' },
  { id: 'freelance', label: 'Freelance', color: 'var(--chart-freelance)' },
  { id: 'other', label: 'Other', color: 'var(--chart-other-income)' },
] as const

type Props = { overview: Schema<'Overview'> }

export function SavingsCard({ overview }: Props) {
  const { period, savings, savings_before_tax: beforeTax } = overview

  return (
    <Card title={period.is_one_month ? 'Monthly savings' : 'Savings'}>
      <p className={styles.amount}>{formatEuro(savings.total)}</p>
      <p className={styles.note}>
        {formatEuro(beforeTax.total)} before setting aside{' '}
        {formatEuro(beforeTax.total - savings.total)} for tax
      </p>
      <div className={styles.split}>
        <ScopeSplit amounts={savings} />
      </div>
      <h3 className={styles.chartTitle}>Income before tax, last 12 months</h3>
      <StackedBarChart
        label="Income"
        data={overview.income_by_month}
        series={sources}
        // Gifts and paybacks would hide how the salaries change.
        initial={['employer', 'freelance']}
      />
    </Card>
  )
}
