import { type ReactNode, useId, useLayoutEffect, useRef } from 'react'
import styles from './Dialog.module.css'

type Props = {
  title: string
  /** The user wants to close it. Stop rendering it then. */
  onClose: () => void
  children: ReactNode
}

/** A window over the page. It is open for as long as it is rendered. */
export function Dialog({ title, onClose, children }: Props) {
  const dialog = useRef<HTMLDialogElement>(null)
  const titleId = useId()

  useLayoutEffect(() => {
    const element = dialog.current
    const before = document.activeElement
    element?.showModal()
    return () => {
      element?.close()
      if (before instanceof HTMLElement) before.focus()
    }
  }, [])

  return (
    <dialog
      ref={dialog}
      aria-labelledby={titleId}
      className={styles.dialog}
      onCancel={(event) => {
        // Escape. The parent decides, and then stops rendering it.
        event.preventDefault()
        onClose()
      }}
      onClose={() => {
        // A browser can close it without asking, after a second Escape.
        if (!dialog.current?.open) onClose()
      }}
    >
      <h2 id={titleId} className={styles.title}>
        {title}
      </h2>
      {children}
      {/* The last one, so the focus starts in the content. */}
      <button
        type="button"
        aria-label="Close"
        className={styles.close}
        onClick={onClose}
      >
        <span aria-hidden>×</span>
      </button>
    </dialog>
  )
}
