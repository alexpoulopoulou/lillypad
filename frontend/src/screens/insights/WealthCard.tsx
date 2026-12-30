import type { Schema } from '../../api/types.ts'
import { AreaChart } from '../../charts/AreaChart.tsx'
import { Card } from '../../components/Card.tsx'
import { formatEuro } from '../../format/money.ts'
import styles from './WealthCard.module.css'

type Props = { wealth: Schema<'WealthMonth'>[]; className?: string }

export function WealthCard({ wealth, className }: Props) {
  return (
    <Card title="Wealth since tracking began" className={className}>
      <p className={styles.amount}>{formatEuro(wealth.at(-1)?.total ?? 0)}</p>
      <AreaChart
        label="Wealth"
        data={wealth}
        extra={[{ id: 'net', label: 'Difference' }]}
      />
    </Card>
  )
}
