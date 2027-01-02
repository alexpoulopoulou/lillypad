import { useRef, useState } from 'react'
import type { Schema } from '../api/types.ts'
import { useOutsidePress } from '../components/useOutsidePress.ts'
import { formatPeriod } from '../format/dates.ts'
import { CustomPeriod } from './CustomPeriod.tsx'
import { presets } from './period.ts'
import styles from './PeriodPicker.module.css'
import { usePeriod } from './usePeriod.ts'

const options = [...presets, { id: 'custom', label: 'Custom' } as const]

type Props = {
  /** The days that the backend used. It knows when a month starts. */
  days?: Pick<Schema<'PeriodInfo'>, 'first_day' | 'last_day'>
}

/**
 * Shows the days of a screen as its title, which opens a menu to choose other
 * ones. The choice is kept in the address.
 */
export function PeriodPicker({ days }: Props) {
  const [period, setPeriod] = usePeriod()
  const [isOpen, setIsOpen] = useState(false)
  const [asking, setAsking] = useState(false)
  const container = useRef<HTMLDivElement>(null)
  const title = useRef<HTMLButtonElement>(null)
  const chosen = 'period' in period ? period.period : 'custom'

  useOutsidePress(container, isOpen, () => setIsOpen(false))

  const close = () => {
    setIsOpen(false)
    // The focus would be lost with the option that had it.
    title.current?.focus()
  }

  return (
    <div
      ref={container}
      className={styles.picker}
      onKeyDown={({ key }) => {
        if (key === 'Escape' && isOpen) close()
      }}
      onBlur={({ currentTarget, relatedTarget }) => {
        // Safari gives a button no focus, and then there is no next element.
        if (relatedTarget && !currentTarget.contains(relatedTarget)) {
          setIsOpen(false)
        }
      }}
    >
      <button
        ref={title}
        type="button"
        aria-expanded={isOpen}
        className={styles.title}
        onClick={() => setIsOpen(!isOpen)}
      >
        <span className={styles.days}>
          {days ? formatPeriod(days.first_day, days.last_day) : '…'}
          <svg
            aria-hidden
            viewBox="0 0 20 20"
            fill="none"
            stroke="currentColor"
            strokeWidth={2}
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <path d="M5 7.5 10 12.5 15 7.5" />
          </svg>
        </span>{' '}
        <span className={styles.name}>
          {options.find(({ id }) => id === chosen)?.label}
        </span>
      </button>
      {isOpen && (
        <div role="group" aria-label="Period" className={styles.menu}>
          {options.map(({ id, label }) => (
            <button
              key={id}
              type="button"
              aria-pressed={id === chosen}
              className={styles.option}
              onClick={() => {
                close()
                if (id === 'custom') setAsking(true)
                else setPeriod({ period: id })
              }}
            >
              {label}
            </button>
          ))}
        </div>
      )}
      {asking && (
        <CustomPeriod
          initial={
            'from' in period
              ? period
              : { from: days?.first_day ?? '', to: days?.last_day ?? '' }
          }
          onChoose={(chosen) => {
            setPeriod(chosen)
            setAsking(false)
          }}
          onClose={() => setAsking(false)}
        />
      )}
    </div>
  )
}
