import type { Schema } from '../../api/types.ts'
import { type Cents, formatEuro } from '../../format/money.ts'
import styles from './List.module.css'

type Props = {
  category: Schema<'CategoryItem'>
  /** What to say about it. The ones that don't apply are left out. */
  details: (string | false | null | undefined)[]
  amount?: Cents | null
  onOpen: () => void
}

/** A category in a list, which opens it. */
export function CategoryRow({ category, details, amount, onOpen }: Props) {
  return (
    <button
      type="button"
      aria-haspopup="dialog"
      className={styles.item}
      onClick={onOpen}
    >
      <span className={styles.text}>
        <span className={styles.name}>{category.name}</span>{' '}
        <span className={styles.muted}>
          {details.filter(Boolean).join(' · ')}
        </span>
      </span>
      {typeof amount === 'number' && (
        <span className={styles.end}>{formatEuro(amount)}</span>
      )}
    </button>
  )
}
