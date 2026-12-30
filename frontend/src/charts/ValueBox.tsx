import type { CSSProperties } from 'react'
import styles from './ValueBox.module.css'

export type ValueRow = { value: string; name: string; color?: string }

type Props = {
  title: string
  rows: readonly ValueRow[]
  /** Where it is, from 0 at the left edge to 1 at the right one. */
  place: number
}

/** The values of the part of a chart that somebody points at. */
export function ValueBox({ title, rows, place }: Props) {
  return (
    <div
      className={styles.box}
      style={{ '--place': `${place * 100}%` } as CSSProperties}
    >
      <p className={styles.title}>{title}</p>
      {rows.map(({ value, name, color }) => (
        <p key={name} className={styles.row}>
          {color && (
            <span
              aria-hidden
              className={styles.key}
              style={{ background: color }}
            />
          )}
          <strong>{value}</strong> <span className={styles.name}>{name}</span>
        </p>
      ))}
      {rows.length === 0 && <p>No data</p>}
    </div>
  )
}
