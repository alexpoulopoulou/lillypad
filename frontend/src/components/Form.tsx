import type { ReactNode } from 'react'
import styles from './Form.module.css'

type Props = {
  onSubmit: () => void
  /** Why the last attempt failed. */
  error?: Error | null
  /** The buttons. One of them has the type `submit`. */
  actions: ReactNode
  children: ReactNode
}

/** Fields below each other, then what went wrong, then the buttons. */
export function Form({ onSubmit, error, actions, children }: Props) {
  return (
    <form
      className={styles.form}
      onSubmit={(event) => {
        event.preventDefault()
        onSubmit()
      }}
    >
      {children}
      {error && (
        <p role="alert" className={styles.error}>
          {error.message}
        </p>
      )}
      <div className={styles.actions}>{actions}</div>
    </form>
  )
}
