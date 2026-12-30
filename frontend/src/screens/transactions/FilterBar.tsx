import { useState } from 'react'
import { Button } from '../../components/Button.tsx'
import { Card } from '../../components/Card.tsx'
import {
  CheckboxField,
  DateField,
  SelectField,
} from '../../components/Fields.tsx'
import { type Day, isDay } from '../../format/dates.ts'
import type { Filters } from './filters.ts'
import styles from './FilterBar.module.css'
import type { Names } from './names.ts'
import { scopes } from './scopes.ts'

/** An empty one is off. */
type Days = { from: Day; to: Day }

type Props = {
  filters: Filters
  onChange: (filters: Filters) => void
  names: Names
  /** For the button that opens them on a phone. */
  id: string
  /** On a wider screen they are always open. */
  isOpen: boolean
}

export function FilterBar({ filters, onChange, names, id, isOpen }: Props) {
  // Days that can't be a filter, such as a year that is still being typed.
  const [draft, setDraft] = useState<Days | null>(null)
  const { from = '', to = '' } = draft ?? filters
  const isReversed = isDay(from) && isDay(to) && to < from

  const change = (changes: Filters) => onChange({ ...filters, ...changes })

  const changeDays = (days: Days) => {
    const isValid = [days.from, days.to].every((day) => !day || isDay(day))
    if (isValid && !(days.from && days.to && days.to < days.from)) {
      setDraft(null)
      change({ from: days.from || undefined, to: days.to || undefined })
    } else {
      setDraft(days)
    }
  }

  return (
    <div id={id} className={isOpen ? undefined : styles.folded}>
      <Card className={styles.bar}>
        <div className={styles.fields}>
          <SelectField
            label="Category"
            disabled={filters.uncategorised}
            value={filters.category_id ?? ''}
            onChange={(id) => change({ category_id: id || undefined })}
            options={[
              { value: '', label: 'All' },
              ...names.categories.map(({ id, name }) => ({
                value: id,
                label: name,
              })),
            ]}
          />
          <SelectField
            label="Account"
            value={filters.account_id ?? ''}
            onChange={(id) => change({ account_id: id || undefined })}
            options={[
              { value: '', label: 'All' },
              ...names.accounts.map(({ account_id, name }) => ({
                value: account_id,
                label: name,
              })),
            ]}
          />
          <SelectField
            label="Scope"
            value={filters.scope ?? ''}
            onChange={(scope) =>
              change({
                scope: scopes.find(({ value }) => value === scope)?.value,
              })
            }
            options={[{ value: '', label: 'All' }, ...scopes]}
          />
          <DateField
            label="From"
            value={from}
            onChange={(day) => changeDays({ from: day, to })}
          />
          <DateField
            label="To"
            value={to}
            onChange={(day) => changeDays({ from, to: day })}
            error={
              isReversed ? 'The last day is before the first one.' : undefined
            }
          />
        </div>
        <div className={styles.end}>
          <CheckboxField
            label="Only without a category"
            value={filters.uncategorised ?? false}
            onChange={(isOn) =>
              change({
                uncategorised: isOn || undefined,
                category_id: undefined,
              })
            }
          />
          {(draft !== null || Object.keys(filters).length > 0) && (
            <Button
              look="quiet"
              onClick={() => {
                setDraft(null)
                onChange({})
              }}
            >
              Clear filters
            </Button>
          )}
        </div>
      </Card>
    </div>
  )
}
