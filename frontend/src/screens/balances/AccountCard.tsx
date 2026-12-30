import { Link } from 'react-router'
import type { Schema } from '../../api/types.ts'
import { Card } from '../../components/Card.tsx'
import { TooltipIcon } from '../../components/TooltipIcon.tsx'
import { type Day, formatShortDay, formatTime } from '../../format/dates.ts'
import { formatEuro, formatShare } from '../../format/money.ts'
import styles from './AccountCard.module.css'
import { findWarning } from './warnings.ts'

type Props = {
  account: Schema<'AccountCard'>
  /** The first day of the running month. */
  monthStart: Day
}

export function AccountCard({ account, monthStart }: Props) {
  const { name, bank, scope, balance, change, share, last_synced_at } = account
  const { consent } = account
  const warning = findWarning(account, new Date())

  return (
    <Card>
      <div className={styles.top}>
        <span aria-hidden className={styles.letter}>
          {bank.charAt(0).toUpperCase()}
        </span>
        <div className={styles.text}>
          <h2 className={styles.name}>{name}</h2>
          <p className={styles.balance}>
            {balance === null ? '–' : formatEuro(balance)}
          </p>
        </div>
      </div>
      <div className={styles.month}>
        {change !== null && (
          <p>
            <strong>
              {change > 0 && '+'}
              {formatEuro(change)}
            </strong>{' '}
            since {formatShortDay(monthStart)}
          </p>
        )}
        {share !== null && <p>{formatShare(share)} of the total</p>}
      </div>
      <div className={styles.details}>
        <p>
          {bank} · {scope === 'business' ? 'Business' : 'Private'}
        </p>
        <p>
          {last_synced_at
            ? `Last synced ${formatTime(last_synced_at)}`
            : 'Never synced'}
        </p>
        {consent && consent.status !== 'healthy' && (
          <p>
            <Link to="/settings/accounts">Link the bank again</Link>
          </p>
        )}
      </div>
      {warning && <TooltipIcon {...warning} />}
    </Card>
  )
}
