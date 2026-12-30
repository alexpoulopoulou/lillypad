import styles from './Legend.module.css'

type Props = {
  items: readonly { label: string; color: string; look: 'bar' | 'line' }[]
}

/** Names the colours of a chart. */
export function Legend({ items }: Props) {
  return (
    <ul className={styles.legend}>
      {items.map(({ label, color, look }) => (
        <li key={label}>
          <span
            aria-hidden
            className={styles[look]}
            style={{ background: color }}
          />
          {label}
        </li>
      ))}
    </ul>
  )
}
