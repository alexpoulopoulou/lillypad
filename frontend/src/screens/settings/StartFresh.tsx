import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { api, load } from '../../api/client.ts'
import { countQuery } from '../../api/queries.ts'
import { Button } from '../../components/Button.tsx'
import { ConfirmDelete } from '../../components/ConfirmDelete.tsx'
import { Notice } from '../../components/Notice.tsx'
import styles from './Account.module.css'

/** Deletes the transactions and the accounts, and keeps how they are sorted. */
export function StartFresh() {
  const count = useQuery(countQuery({}))
  const [asking, setAsking] = useState(false)
  // The banks that the app can still read, once everything is deleted.
  const [openBanks, setOpenBanks] = useState<string[]>()

  return (
    <div className={styles.content}>
      <p className={styles.about}>
        Delete all transactions and bank accounts. Your categories, budgets,
        rules and figures stay.
      </p>
      <div>
        <Button look="danger" onClick={() => setAsking(true)}>
          Delete transactions and accounts
        </Button>
      </div>
      {openBanks && (
        <Notice>
          <p>Your transactions and bank accounts are deleted.</p>
          {openBanks.length > 0 && (
            <p>
              The access to {openBanks.join(', ')} couldn’t be ended. You can
              end it in the bank’s own app, or it ends by itself later.
            </p>
          )}
        </Notice>
      )}
      {asking && (
        <ConfirmDelete
          title="Start fresh?"
          remove={async () => {
            const { open_banks } = await load(api.DELETE('/api/v1/data'))
            setOpenBanks(open_banks)
          }}
          onCancel={() => setAsking(false)}
          onDeleted={() => setAsking(false)}
        >
          <p>
            This deletes {describe(count.data)}, also what you added by hand,
            and every bank account. It also ends the access to your banks, so
            you need to link them again.
          </p>
          <p>
            If you may need the transactions later, save them to Google Sheets
            first.
          </p>
        </ConfirmDelete>
      )}
    </div>
  )
}

function describe(count: number | undefined): string {
  if (count === undefined) return 'all transactions'
  return count === 1 ? '1 transaction' : `all ${count} transactions`
}
