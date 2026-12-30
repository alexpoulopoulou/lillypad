import { useQuery } from '@tanstack/react-query'
import { categoriesQuery } from '../../api/queries.ts'
import type { Schema } from '../../api/types.ts'
import { Card } from '../../components/Card.tsx'
import { Loaded } from '../../components/Loaded.tsx'
import { Empty } from '../../components/States.tsx'
import { formatEuro } from '../../format/money.ts'
import { sources, types } from './categoryTypes.ts'
import styles from './List.module.css'
import { SettingsPage } from './SettingsPage.tsx'

type Category = Schema<'CategoryItem'>

/** The categories by type, each with what only its type has. */
export function Categories() {
  const query = useQuery(categoriesQuery)

  return (
    <SettingsPage title="Categories">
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
                        <CategoryRow category={category} />
                      </li>
                    ))}
                  </ul>
                </Card>
              )
            })}
          </>
        )}
      </Loaded>
    </SettingsPage>
  )
}

function CategoryRow({ category }: { category: Category }) {
  const { name, default_scope, monthly_budget, is_taxable } = category
  const source = sources.find(({ value }) => value === category.income_source)
  const details = [
    source?.label,
    is_taxable && 'Taxable',
    default_scope && (default_scope === 'business' ? 'Business' : 'Private'),
  ].filter(Boolean)

  return (
    <div className={styles.item}>
      <span className={styles.text}>
        <span className={styles.name}>{name}</span>{' '}
        <span className={styles.muted}>{details.join(' · ')}</span>
      </span>
      {monthly_budget !== null && (
        <span className={styles.end}>{formatEuro(monthly_budget)} a month</span>
      )}
    </div>
  )
}
