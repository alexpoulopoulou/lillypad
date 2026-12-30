import { useState } from 'react'
import type { Schema } from '../../api/types.ts'
import { Button } from '../../components/Button.tsx'
import { Card } from '../../components/Card.tsx'
import { formatTime } from '../../format/dates.ts'
import { describeConsent } from '../balances/warnings.ts'
import { AccountDialog } from './AccountDialog.tsx'
import styles from './BankCard.module.css'
import { LinkBank } from './LinkBank.tsx'
import listStyles from './List.module.css'

type Account = Schema<'AccountCard'>

type Props = { bank: string; accounts: Account[] }

export function BankCard({ bank, accounts }: Props) {
  const [linking, setLinking] = useState(false)
  const needsLink = accounts.some(
    ({ consent }) => consent && consent.status !== 'healthy',
  )
  const [opened, setOpened] = useState<Account | null>(null)

  return (
    <Card title={bank}>
      <ul className={listStyles.list}>
        {accounts.map((account) => (
          <li key={account.account_id}>
            <AccountRow account={account} onOpen={() => setOpened(account)} />
          </li>
        ))}
      </ul>
      {needsLink && (
        <Button onClick={() => setLinking(true)}>Link again</Button>
      )}
      {linking && (
        <LinkBank
          again={{
            bank,
            customerType: accounts.every(({ scope }) => scope === 'business')
              ? 'business'
              : 'personal',
          }}
          onClose={() => setLinking(false)}
        />
      )}
      {opened && (
        <AccountDialog account={opened} onClose={() => setOpened(null)} />
      )}
    </Card>
  )
}

const looks = {
  healthy: undefined,
  expiring: styles.warning,
  expired: styles.danger,
}

type RowProps = { account: Account; onOpen: () => void }

function AccountRow({ account, onOpen }: RowProps) {
  const { name, scope, consent, last_synced_at, last_sync_error } = account
  return (
    <button
      type="button"
      aria-haspopup="dialog"
      className={listStyles.item}
      onClick={onOpen}
    >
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
    </button>
  )
}
