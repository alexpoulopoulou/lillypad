import type { ReactNode } from 'react'
import styles from './Notice.module.css'

/** Something to know before or after a change. It is read out as it appears. */
export function Notice({ children }: { children: ReactNode }) {
  return (
    <div role="status" className={styles.notice}>
      {children}
    </div>
  )
}
