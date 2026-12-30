import { Button } from '../../components/Button.tsx'
import { Card } from '../../components/Card.tsx'
import { SelectField } from '../../components/Fields.tsx'
import type { Filters } from './filters.ts'
import styles from './FilterBar.module.css'
import type { Names } from './names.ts'
import { scopes } from './scopes.ts'

type Props = {
  filters: Filters
  onChange: (filters: Filters) => void
  names: Names
}

export function FilterBar({ filters, onChange, names }: Props) {
  const change = (changes: Filters) => onChange({ ...filters, ...changes })

  return (
    <Card className={styles.bar}>
      <div className={styles.fields}>
        <SelectField
          label="Category"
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
      </div>
      <div className={styles.end}>
        {Object.keys(filters).length > 0 && (
          <Button look="quiet" onClick={() => onChange({})}>
            Clear filters
          </Button>
        )}
      </div>
    </Card>
  )
}
