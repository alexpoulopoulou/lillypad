import type { Schema } from '../../api/types.ts'
import { Notice } from '../../components/Notice.tsx'
import styles from './SyncNow.module.css'

type Props = {
  running: boolean
  error: Error | null
  results: Schema<'AccountSync'>[] | undefined
}

/** Says what a sync does or did. */
export function SyncResult({ running, error, results }: Props) {
  if (running) {
    return <Notice>Reading your banks. This can take a minute.</Notice>
  }
  // Such as another sync that is running already.
  if (error) return <Notice kind="error">{error.message}</Notice>
  if (!results) return null
  const added = results.reduce((sum, result) => sum + result.added, 0)
  const failed = results.filter(({ error }) => error !== null)

  return (
    <Notice>
      <p>
        {added === 0
          ? 'No new transactions.'
          : added === 1
            ? '1 new transaction.'
            : `${added} new transactions.`}
      </p>
      {failed.length > 0 && (
        <ul className={styles.errors}>
          {failed.map(({ account_id, name, error }) => (
            <li key={account_id}>
              {name}: {error}
            </li>
          ))}
        </ul>
      )}
    </Notice>
  )
}
