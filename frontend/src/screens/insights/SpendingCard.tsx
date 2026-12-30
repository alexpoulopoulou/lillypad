import type { Schema } from '../../api/types.ts'
import { DonutChart } from '../../charts/DonutChart.tsx'
import { expenseSeries } from '../../charts/expenseSeries.ts'
import { Card } from '../../components/Card.tsx'
import { type Cents, formatEuro, formatShare } from '../../format/money.ts'
import styles from './SpendingCard.module.css'

type Props = { spending: Schema<'SpendingSplit'>; className?: string }

/** What the expenses are made of. */
export function SpendingCard({ spending, className }: Props) {
  const types = expenseSeries.map((type) => ({
    ...type,
    amount: spending[type.id].total,
    largest: spending[type.id].largest,
  }))
  // A type with more refunds than expenses has no share, as in the chart.
  const whole = types.reduce((sum, { amount }) => sum + Math.max(0, amount), 0)

  return (
    <Card title="Fixed and variable expenses" className={className}>
      {whole === 0 ? (
        <p className={styles.empty}>No expenses in this period.</p>
      ) : (
        <div className={styles.content}>
          <DonutChart slices={types} />
          <table className={styles.table}>
            <thead hidden>
              <tr>
                <th scope="col">Type</th>
                <th scope="col">Share</th>
                <th scope="col">Amount</th>
              </tr>
            </thead>
            {types
              .filter(
                ({ id, amount }) => id !== 'uncategorised' || amount !== 0,
              )
              .map(({ id, label, color, amount, largest }) => (
                <tbody key={id}>
                  <tr>
                    <th scope="row">
                      <span
                        aria-hidden
                        className={styles.key}
                        style={{ background: color }}
                      />
                      {label}
                    </th>
                    <td>{formatShare(Math.max(0, amount) / whole)}</td>
                    <td>{format(amount)}</td>
                  </tr>
                  {largest.map((category) => (
                    <tr key={category.category_id} className={styles.category}>
                      <th scope="row" colSpan={2}>
                        {category.name}
                      </th>
                      <td>{format(category.amount)}</td>
                    </tr>
                  ))}
                </tbody>
              ))}
          </table>
        </div>
      )}
    </Card>
  )
}

function format(cents: Cents): string {
  return formatEuro(cents, { alwaysShowCents: true })
}
