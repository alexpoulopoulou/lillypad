import { useState } from 'react'
import { Button } from '../components/Button.tsx'
import { Dialog } from '../components/Dialog.tsx'
import { DateField } from '../components/Fields.tsx'
import type { Day } from '../format/dates.ts'
import styles from './CustomPeriod.module.css'

type Days = { from: Day; to: Day }

type Props = {
  /** The days to start with. */
  initial: Days
  onChoose: (days: Days) => void
  onClose: () => void
}

/** Asks for the first and the last day of a period. */
export function CustomPeriod({ initial, onChoose, onClose }: Props) {
  const [from, setFrom] = useState(initial.from)
  const [to, setTo] = useState(initial.to)
  const [error, setError] = useState<string>()

  return (
    <Dialog title="Custom period" onClose={onClose}>
      <form
        className={styles.form}
        onSubmit={(event) => {
          event.preventDefault()
          if (to < from) {
            setError('The last day is before the first one.')
          } else {
            onChoose({ from, to })
          }
        }}
      >
        <DateField label="First day" required value={from} onChange={setFrom} />
        <DateField
          label="Last day"
          required
          value={to}
          onChange={setTo}
          error={error}
        />
        <Button type="submit">Show</Button>
      </form>
    </Dialog>
  )
}
