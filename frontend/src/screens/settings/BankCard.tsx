import { useState } from 'react'
import type { Schema } from '../../api/types.ts'
import { Button } from '../../components/Button.tsx'
import { Card } from '../../components/Card.tsx'
import { Notice } from '../../components/Notice.tsx'
import { formatTime } from '../../format/dates.ts'
import { describeConsent } from '../balances/warnings.ts'
import { AccountDialog } from './AccountDialog.tsx'
import styles from './BankCard.module.css'
import { DisconnectBank } from './DisconnectBank.tsx'
import { LinkBank } from './LinkBank.tsx'
import listStyles from './List.module.css'

type Account = Schema<'AccountCard'>

type Props = { bank: string; accounts: Account[] }

export function BankCard({ bank, accounts }: Props) {
  const [linking, setLinking] = useState(false)
  const needsLink = accounts.some(
    ({ consent }) => consent?.status !== 'healthy',
  )
  const isLinked = accounts.some(({ consent }) => consent !== null)
  const [asking, setAsking] = useState(false)
  // After disconnecting, if the access could not be ended at the bank.
  const [isOpen, setIsOpen] = useState(false)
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
      <div className={styles.actions}>
        {needsLink && (
          <Button onClick={() => setLinking(true)}>Link again</Button>
        )}
        {isLinked && (
          <span className={listStyles.links}>
            <button
              type="button"
              aria-haspopup="dialog"
              onClick={() => setAsking(true)}
            >
              Disconnect
            </button>
          </span>
        )}
      </div>
      {isOpen && !isLinked && (
        <div className={styles.notice}>
          <Notice>
            Lillypad doesn’t read this bank any more, but the access couldn’t be
            ended at the bank. You can end it in the bank’s own app, or it ends
            by itself later.
          </Notice>
        </div>
      )}
      {asking && (
        <DisconnectBank
          bank={bank}
          onCancel={() => setAsking(false)}
          onDone={(isOpen) => {
            setAsking(false)
            setIsOpen(isOpen)
          }}
        />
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
        {consent ? (
          <span className={`${styles.details} ${looks[consent.status] ?? ''}`}>
            {describeConsent(consent, new Date())}
          </span>
        ) : (
          <span className={styles.details}>Not linked.</span>
        )}
      </span>
      <span className={listStyles.muted}>
        {scope === 'business' ? 'Business' : 'Private'}
      </span>
    </button>
  )
}
