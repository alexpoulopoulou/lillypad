import type { CSSProperties } from 'react'
import styles from './FilterButtons.module.css'

type ChoiceProps<Id extends string> = {
  /** Names the row for screen readers. */
  label: string
  options: readonly { id: Id; label: string }[]
  /** `null` if none of them is chosen. */
  value: Id | null
  onChange: (id: Id) => void
  /** Puts them in one bar, which is as wide as a phone. */
  isJoined?: boolean
}

/** A row of buttons where one is chosen, such as the presets of the period. */
export function ChoiceButtons<Id extends string>({
  label,
  options,
  value,
  onChange,
  isJoined = false,
}: ChoiceProps<Id>) {
  return (
    <div
      role="group"
      aria-label={label}
      className={isJoined ? styles.joined : styles.row}
    >
      {options.map((option) => (
        <button
          key={option.id}
          type="button"
          aria-pressed={option.id === value}
          className={styles.choice}
          onClick={() => onChange(option.id)}
        >
          {option.label}
        </button>
      ))}
    </div>
  )
}

type ToggleProps<Id extends string> = {
  /** Names the row for screen readers. */
  label: string
  /** The colour is a CSS value, such as `var(--chart-fixed)`. */
  options: readonly { id: Id; label: string; color: string }[]
  /** The ones that are on. */
  value: readonly Id[]
  onChange: (ids: Id[]) => void
}

/** A row of buttons that are each on or off. It is also the legend of a chart. */
export function ToggleButtons<Id extends string>({
  label,
  options,
  value,
  onChange,
}: ToggleProps<Id>) {
  const toggle = (id: Id) =>
    onChange(
      value.includes(id) ? value.filter((on) => on !== id) : [...value, id],
    )

  return (
    <div role="group" aria-label={label} className={styles.row}>
      {options.map(({ id, label, color }) => (
        <button
          key={id}
          type="button"
          aria-pressed={value.includes(id)}
          className={styles.toggle}
          style={{ '--dot-color': color } as CSSProperties}
          onClick={() => toggle(id)}
        >
          <span aria-hidden className={styles.dot} />
          {label}
        </button>
      ))}
    </div>
  )
}
