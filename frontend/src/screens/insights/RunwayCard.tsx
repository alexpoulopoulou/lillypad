import type { Schema } from '../../api/types.ts'
import { NappingCat } from '../../cat/NappingCat.tsx'
import { Card } from '../../components/Card.tsx'
import { formatEuro } from '../../format/money.ts'
import styles from './RunwayCard.module.css'

type Runway = Schema<'RunwayInfo'>

type Props = { runway: Runway }

/** How long the money would last without any income. */
export function RunwayCard({ runway }: Props) {
  const months =
    runway.months === null ? null : Math.round(runway.months * 10) / 10

  return (
    <Card title="Runway" className={styles.card}>
      <p className={styles.months}>
        {months === null ? (
          '–'
        ) : (
          <>
            {months.toLocaleString('en-GB')}{' '}
            <span>{months === 1 ? 'month' : 'months'}</span>
          </>
        )}
      </p>
      <div className={styles.lower}>
        <NappingCat className={styles.cat} />
        {months === null ? (
          <p className={styles.reason}>{explain(runway)}</p>
        ) : (
          <Basis runway={runway} />
        )}
      </div>
    </Card>
  )
}

function Basis({ runway }: Props) {
  const { month_count: count } = runway
  return (
    <dl className={styles.basis}>
      <div>
        <dt>Total balance</dt>
        <dd>{formatEuro(runway.total_balance ?? 0)}</dd>
      </div>
      <div>
        <dt>Average expenses</dt>
        <dd>{formatEuro(runway.average_expenses ?? 0)}</dd>
      </div>
      <div>
        <dt>Based on</dt>
        <dd>
          {count === 1
            ? 'the last full month'
            : `the last ${count} full months`}
        </dd>
      </div>
    </dl>
  )
}

/** Tells what is missing. */
function explain(runway: Runway): string {
  if (runway.total_balance === null) return 'No balance is known yet.'
  if (runway.month_count === 0) return 'Needs at least one full month of data.'
  return 'There were no expenses in the last full months.'
}
