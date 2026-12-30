import type { Schema } from '../../api/types.ts'
import { Card } from '../../components/Card.tsx'
import { TooltipIcon } from '../../components/TooltipIcon.tsx'
import { formatLongMonth } from '../../format/dates.ts'
import { formatEuro } from '../../format/money.ts'
import styles from './ChangesCard.module.css'

type Changes = Schema<'Changes'>

type Props = { changes: Changes }

/** The categories that differ most from a usual month. */
export function ChangesCard({ changes }: Props) {
  const { categories, month_count: count } = changes
  const largest = Math.max(
    ...categories.map(({ difference }) => Math.abs(difference)),
  )

  return (
    <Card title={`What changed, ${formatLongMonth(changes.month)}`}>
      {count > 0 && <TooltipIcon kind="help" messages={explain(changes)} />}
      {categories.length === 0 ? (
        <p className={styles.empty}>
          {count > 0
            ? 'Nothing differs from your usual month.'
            : 'Needs at least one full month to compare with.'}
        </p>
      ) : (
        <ul className={styles.list}>
          {categories.map(
            ({ category_id, name, amount, usual, difference }) => (
              <li key={category_id}>
                <div className={styles.category}>
                  <p className={styles.name}>{name}</p>
                  <p className={styles.usual}>
                    {formatEuro(amount)}, usually {formatEuro(usual)}
                  </p>
                </div>
                <div aria-hidden className={styles.bar}>
                  <span
                    className={difference > 0 ? styles.more : styles.less}
                    style={{
                      // The largest one fills its half.
                      width: `${(Math.abs(difference) / largest) * 50}%`,
                    }}
                  />
                </div>
                <p className={styles.difference}>
                  {difference > 0 && '+'}
                  {formatEuro(difference)}
                </p>
              </li>
            ),
          )}
        </ul>
      )}
    </Card>
  )
}

/** Says what the month is compared with. */
function explain({ is_running, month_count: count }: Changes): string[] {
  const before =
    count === 1
      ? 'the full month before'
      : `the ${count} full months before, on average`
  if (!is_running) return [`The month is compared with ${before}.`]
  return [
    `The month isn't over, so it is compared with the same days in ${before}.`,
    'Fixed bills are compared with whole months, and only appear when they are higher than usual.',
  ]
}
