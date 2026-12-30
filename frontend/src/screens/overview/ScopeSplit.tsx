import type { Schema } from '../../api/types.ts'
import { formatEuro } from '../../format/money.ts'
import styles from './ScopeSplit.module.css'

type Props = { amounts: Schema<'AmountByScope'> }

/** The business and the private part of an amount. */
export function ScopeSplit({ amounts }: Props) {
  return (
    <dl className={styles.split}>
      <div>
        <dt>Business</dt>
        <dd>{formatEuro(amounts.business)}</dd>
      </div>
      <div>
        <dt>Private</dt>
        <dd>{formatEuro(amounts.private)}</dd>
      </div>
    </dl>
  )
}
