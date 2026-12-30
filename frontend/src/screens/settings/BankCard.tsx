import type { Schema } from '../../api/types.ts'
import { Card } from '../../components/Card.tsx'
import { formatTime } from '../../format/dates.ts'
import { describeConsent } from '../balances/warnings.ts'
import styles from './BankCard.module.css'
import listStyles from './List.module.css'

type Account = Schema<'AccountCard'>

type Props = { bank: string; accounts: Account[] }

export function BankCard({ bank, accounts }: Props) {
  return (
    <Card title={bank}>
      <ul className={listStyles.list}>
        {accounts.map((account) => (
          <li key={account.account_id}>
            <AccountRow account={account} />
          </li>
        ))}
      </ul>
    </Card>
  )
}

const looks = {
  healthy: undefined,
  expiring: styles.warning,
  expired: styles.danger,
}

function AccountRow({ account }: { account: Account }) {
  const { name, scope, consent, last_synced_at, last_sync_error } = account
  return (
    <div className={listStyles.item}>
      <span className={listStyles.text}>
        <span className={listStyles.name}>{name}</span>{' '}
        <span className={styles.details}>
          {last_synced_at
            ? `Last synced ${formatTime(last_synced_at)}.`
            : 'Never synced.'}
        </span>{' '}
        {last_sync_error && (
          <span className={`${styles.details} ${styles.danger}`}>
            The last sync failed. {last_sync_error}
          </span>
        )}{' '}
        {consent && (
          <span className={`${styles.details} ${looks[consent.status] ?? ''}`}>
            {describeConsent(consent, new Date())}
          </span>
        )}
      </span>
      <span className={listStyles.muted}>
        {scope === 'business' ? 'Business' : 'Private'}
      </span>
    </div>
  )
}
