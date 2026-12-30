import type { Schema } from '../api/types.ts'
import { ChoiceButtons } from '../components/FilterButtons.tsx'
import { formatPeriod } from '../format/dates.ts'
import { presets } from './period.ts'
import styles from './PeriodPicker.module.css'
import { usePeriod } from './usePeriod.ts'

type Props = {
  /** The days that the backend used. It knows when a month starts. */
  days?: Pick<Schema<'PeriodInfo'>, 'first_day' | 'last_day'>
}

/** Chooses the period of a screen, and keeps it in the address. */
export function PeriodPicker({ days }: Props) {
  const [period, setPeriod] = usePeriod()

  return (
    <div>
      <ChoiceButtons
        label="Period"
        options={presets}
        value={'period' in period ? period.period : null}
        onChange={(preset) => setPeriod({ period: preset })}
      />
      <p className={styles.days}>
        {days && formatPeriod(days.first_day, days.last_day)}
      </p>
    </div>
  )
}
