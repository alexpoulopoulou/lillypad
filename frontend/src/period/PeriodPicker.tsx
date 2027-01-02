import { useState } from 'react'
import type { Schema } from '../api/types.ts'
import { ChoiceButtons } from '../components/FilterButtons.tsx'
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

/** Chooses the period of a screen, and keeps it in the address. */
export function PeriodPicker({ days }: Props) {
  const [period, setPeriod] = usePeriod()
  const [asking, setAsking] = useState(false)

  return (
    <div className={styles.picker}>
      <ChoiceButtons
        isJoined
        label="Period"
        options={options}
        value={'period' in period ? period.period : 'custom'}
        onChange={(choice) => {
          if (choice === 'custom') setAsking(true)
          else setPeriod({ period: choice })
        }}
      />
      <p className={styles.days}>
        {days && formatPeriod(days.first_day, days.last_day)}
      </p>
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
