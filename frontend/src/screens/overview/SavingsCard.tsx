import type { Schema } from '../../api/types.ts'
import { Card } from '../../components/Card.tsx'
import { formatEuro } from '../../format/money.ts'
import styles from './cards.module.css'
import { ScopeSplit } from './ScopeSplit.tsx'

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
    </Card>
  )
}
