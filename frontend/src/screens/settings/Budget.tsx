import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { categoriesQuery } from '../../api/queries.ts'
import type { Schema } from '../../api/types.ts'
import { Button } from '../../components/Button.tsx'
import { Card } from '../../components/Card.tsx'
import { Loaded } from '../../components/Loaded.tsx'
import { Empty } from '../../components/States.tsx'
import { formatEuro } from '../../format/money.ts'
import { CategoryDialog } from './CategoryDialog.tsx'
import { sources, types } from './categoryTypes.ts'
import styles from './List.module.css'
import { SettingsPage } from './SettingsPage.tsx'

type Category = Schema<'CategoryItem'>

/** The categories and their budgets, by type, each with what only its type has. */
export function Budget() {
  const query = useQuery(categoriesQuery)
  const [adding, setAdding] = useState(false)
  const [opened, setOpened] = useState<Category | null>(null)

  return (
    <SettingsPage title="Budget">
      <div className={styles.actions}>
        <Button onClick={() => setAdding(true)}>Add category</Button>
      </div>
      <Loaded query={query} className={styles.cards}>
        {(categories) => (
          <>
            {categories.length === 0 && <Empty message="No categories yet." />}
            {types.map(({ value, label }) => {
              const ofType = categories.filter(({ type }) => type === value)
              if (ofType.length === 0) return null
              return (
                <Card key={value} title={label}>
                  <ul className={styles.list}>
                    {ofType.map((category) => (
                      <li key={category.id}>
                        <CategoryRow
                          category={category}
                          onOpen={() => setOpened(category)}
                        />
                      </li>
                    ))}
                  </ul>
                </Card>
              )
            })}
          </>
        )}
      </Loaded>
      {adding && <CategoryDialog onClose={() => setAdding(false)} />}
      {opened && (
        <CategoryDialog category={opened} onClose={() => setOpened(null)} />
      )}
    </SettingsPage>
  )
}

type RowProps = { category: Category; onOpen: () => void }

function CategoryRow({ category, onOpen }: RowProps) {
  const { name, default_scope, monthly_budget, is_taxable } = category
  const source = sources.find(({ value }) => value === category.income_source)
  const details = [
    source?.label,
    is_taxable && 'Taxable',
    default_scope && (default_scope === 'business' ? 'Business' : 'Private'),
  ].filter(Boolean)

  return (
    <button
      type="button"
      aria-haspopup="dialog"
      className={styles.item}
      onClick={onOpen}
    >
      <span className={styles.text}>
        <span className={styles.name}>{name}</span>{' '}
        <span className={styles.muted}>{details.join(' · ')}</span>
      </span>
      {monthly_budget !== null && (
        <span className={styles.end}>{formatEuro(monthly_budget)} a month</span>
      )}
    </button>
  )
}
