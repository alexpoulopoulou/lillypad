import { useEffect, useId, useRef, useState } from 'react'
import styles from './TooltipIcon.module.css'

const triangle =
  'M8.7 3.2 1.9 14.9A1.5 1.5 0 0 0 3.2 17.2H16.8A1.5 1.5 0 0 0 18.1 14.9L11.3 3.2A1.5 1.5 0 0 0 8.7 3.2ZM10 7.6V11.2M10 14V14.05'
const questionMark =
  'M10 2.2A7.8 7.8 0 1 0 10 17.8A7.8 7.8 0 1 0 10 2.2ZM7.8 7.9A2.2 2.2 0 1 1 10.9 9.9C10.3 10.2 10 10.6 10 11.3M10 13.9V13.95'

const kinds = {
  help: { label: 'Explanation', path: questionMark },
  warning: { label: 'Warning', path: triangle },
  danger: { label: 'Problem', path: triangle },
}

type Props = {
  kind: keyof typeof kinds
  messages: readonly string[]
}

/**
 * An icon in the top right corner of a card. Its messages appear on hover, tap
 * or keyboard focus.
 */
export function TooltipIcon({ kind, messages }: Props) {
  const { label, path } = kinds[kind]
  const [open, setOpen] = useState(false)
  const container = useRef<HTMLDivElement>(null)
  const id = useId()

  // On a touch screen, the pointer never leaves the icon.
  useEffect(() => {
    if (!open) return
    const close = ({ target }: PointerEvent) => {
      if (!container.current?.contains(target as Node)) setOpen(false)
    }
    document.addEventListener('pointerdown', close)
    return () => document.removeEventListener('pointerdown', close)
  }, [open])

  return (
    <div
      ref={container}
      className={styles.container}
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => setOpen(false)}
    >
      <button
        type="button"
        aria-label={label}
        aria-describedby={id}
        className={`${styles.button} ${styles[kind]}`}
        onClick={() => setOpen(true)}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        onKeyDown={({ key }) => {
          if (key === 'Escape') setOpen(false)
        }}
      >
        <svg
          aria-hidden
          viewBox="0 0 20 20"
          fill="none"
          stroke="currentColor"
          strokeWidth={1.6}
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <path d={path} />
        </svg>
      </button>
      <div id={id} role="tooltip" hidden={!open} className={styles.messages}>
        {messages.map((message) => (
          <p key={message}>{message}</p>
        ))}
      </div>
    </div>
  )
}
