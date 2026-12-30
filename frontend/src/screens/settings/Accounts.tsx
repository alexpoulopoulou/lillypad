import { useMutation, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { api, load } from '../../api/client.ts'
import { balancesQuery } from '../../api/queries.ts'
import { Button } from '../../components/Button.tsx'
import { Loaded } from '../../components/Loaded.tsx'
import { Empty } from '../../components/States.tsx'
import { BankCard } from './BankCard.tsx'
import { LinkBank } from './LinkBank.tsx'
import { LinkResult } from './LinkResult.tsx'
import styles from './List.module.css'
import { SettingsPage } from './SettingsPage.tsx'
import { SyncResult } from './SyncResult.tsx'

/** The accounts of each bank, and if the app can still read them. */
export function Accounts() {
  const query = useQuery(balancesQuery)
  const [linking, setLinking] = useState(false)
  const sync = useMutation({
    mutationFn: () => load(api.POST('/api/v1/bank/sync')),
  })
  const canSync = query.data?.accounts.some(({ consent }) => consent !== null)

  return (
    <SettingsPage title="Bank accounts">
      <div className={styles.actions}>
        <Button onClick={() => setLinking(true)}>Link a bank</Button>
        {canSync && (
          <Button
            look="quiet"
            busy={sync.isPending}
            onClick={() => sync.mutate()}
          >
            Sync now
          </Button>
        )}
      </div>
      <div className={styles.messages}>
        <LinkResult />
        <SyncResult
          running={sync.isPending}
          error={sync.error}
          results={sync.data}
        />
      </div>
      <Loaded query={query} className={styles.cards}>
        {({ accounts }) => {
          const banks = [...new Set(accounts.map(({ bank }) => bank))]
          if (banks.length === 0) {
            return <Empty message="No bank is linked yet." />
          }
          return banks.map((bank) => (
            <BankCard
              key={bank}
              bank={bank}
              accounts={accounts.filter((account) => account.bank === bank)}
            />
          ))
        }}
      </Loaded>
      {linking && <LinkBank onClose={() => setLinking(false)} />}
    </SettingsPage>
  )
}
