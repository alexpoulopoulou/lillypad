import type { ReactNode } from 'react'
import styles from './Notice.module.css'

type Props = { kind?: 'info' | 'error'; children: ReactNode }

/** Something to know before or after a change. It is read out as it appears. */
export function Notice({ kind = 'info', children }: Props) {
  return (
    <div
      role={kind === 'error' ? 'alert' : 'status'}
      className={`${styles.notice} ${styles[kind]}`}
    >
      {children}
    </div>
  )
}
