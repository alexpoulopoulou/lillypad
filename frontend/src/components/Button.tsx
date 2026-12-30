import type { ComponentProps } from 'react'
import styles from './Button.module.css'

type Props = Omit<ComponentProps<'button'>, 'className' | 'disabled'> & {
  /** `danger` is for deleting. */
  look?: 'main' | 'quiet' | 'danger'
  /** Its action is running, so it can't start again. */
  busy?: boolean
}

export function Button({
  look = 'main',
  busy = false,
  type = 'button',
  onClick,
  children,
  ...rest
}: Props) {
  return (
    <button
      {...rest}
      type={type}
      className={`${styles.button} ${styles[look]}`}
      // Unlike `disabled`, this keeps the keyboard focus on the button.
      aria-disabled={busy}
      aria-busy={busy}
      onClick={(event) => {
        if (busy) {
          // This also stops the form from being sent again.
          event.preventDefault()
        } else {
          onClick?.(event)
        }
      }}
    >
      {busy && <span aria-hidden className={styles.spinner} />}
      {children}
    </button>
  )
}
