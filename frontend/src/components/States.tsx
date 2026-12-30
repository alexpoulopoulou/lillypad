import type { ReactNode } from 'react'
import { Button } from './Button.tsx'
import { Card } from './Card.tsx'
import styles from './States.module.css'

/** Shown while a screen waits for its data. */
export function Loading() {
  return (
    <p role="status" className={styles.loading}>
      Loading…
    </p>
  )
}

type LoadErrorProps = {
  error: Error
  onRetry: () => void
  /** The next attempt is running. */
  retrying?: boolean
}

/** Shown when the data of a screen can't be loaded. */
export function LoadError({ error, onRetry, retrying }: LoadErrorProps) {
  return (
    <Card>
      <div role="alert" className={styles.message}>
        <p>{error.message}</p>
        <Button look="quiet" busy={retrying} onClick={onRetry}>
          Try again
        </Button>
      </div>
    </Card>
  )
}

type EmptyProps = {
  message: string
  /** What to do about it, such as a link. */
  children?: ReactNode
}

/** Shown when there is nothing to show yet. */
export function Empty({ message, children }: EmptyProps) {
  return (
    <Card>
      <div className={styles.message}>
        <p>{message}</p>
        {children}
      </div>
    </Card>
  )
}
