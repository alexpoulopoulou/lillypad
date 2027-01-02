import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { categoriesQuery, settingsQuery } from '../../api/queries.ts'
import type { Schema } from '../../api/types.ts'
import { Button } from '../../components/Button.tsx'
import { Card } from '../../components/Card.tsx'
import { Loaded } from '../../components/Loaded.tsx'
import { Empty } from '../../components/States.tsx'
import { getToday } from '../../format/dates.ts'
import { formatEuro } from '../../format/money.ts'
import {
  type BudgetMonth,
  budgetIn,
  isCopied,
  monthOf,
  nameOfMonth,
  shiftMonth,
} from './budgets.ts'
import { CategoryDialog } from './CategoryDialog.tsx'
import { sources, types } from './categoryTypes.ts'
import styles from './List.module.css'
import { SettingsPage } from './SettingsPage.tsx'

type Category = Schema<'CategoryItem'>

const expenseTypes = types.filter(({ value }) => value !== 'income')

/** The categories and their budgets, by type, each with what only its type has. */
export function Budget() {
  // The settings say on which day a month starts.
  const settings = useQuery(settingsQuery)

  return (
    <SettingsPage title="Budget">
      <Loaded query={settings}>
        {({ month_start_day }) => (
          <Categories month={monthOf(getToday(), month_start_day)} />
        )}
      </Loaded>
    </SettingsPage>
  )
}

type Props = {
  /** The running one. */
  month: BudgetMonth
}

function Categories({ month }: Props) {
  const query = useQuery(categoriesQuery)
  const [adding, setAdding] = useState<Category['type'] | null>(null)
  const [opened, setOpened] = useState<Category | null>(null)

  return (
    <>
      <Loaded query={query} className={styles.groups}>
        {(categories) => {
          const planned = categories.reduce(
            (sum, { budgets }) => sum + (budgetIn(budgets, month) ?? 0),
            0,
          )
          const income = categories.filter(({ type }) => type === 'income')
          return (
            <>
              <section className={styles.cards}>
                <div className={styles.head}>
                  <h2>Expenses and budgets</h2>
                  <Button onClick={() => setAdding('variable')}>
                    Add expense category
                  </Button>
                </div>
                {planned > 0 && (
                  <p className={styles.total}>
                    You plan to spend <strong>{formatEuro(planned)}</strong> in{' '}
                    {nameOfMonth(month)}
                  </p>
                )}
                {categories.length === income.length && (
                  <Empty message="No expense categories yet, such as rent or groceries." />
                )}
                {expenseTypes.map(({ value, label }) => {
                  const ofType = categories.filter(({ type }) => type === value)
                  if (ofType.length === 0) return null
                  return (
                    <Card
                      key={value}
                      title={
                        value === 'fixed'
                          ? `${label}, every month`
                          : `${label}, ${nameOfMonth(month)}`
                      }
                      level={3}
                    >
                      <CategoryList
                        categories={ofType}
                        month={month}
                        onOpen={setOpened}
                      />
                    </Card>
                  )
                })}
              </section>
              <section className={styles.cards}>
                <div className={styles.head}>
                  <h2>Income</h2>
                  <Button onClick={() => setAdding('income')}>
                    Add income category
                  </Button>
                </div>
                {income.length === 0 ? (
                  <Empty message="No income categories yet, such as a salary." />
                ) : (
                  <Card>
                    <CategoryList
                      categories={income}
                      month={month}
                      onOpen={setOpened}
                    />
                  </Card>
                )}
              </section>
            </>
          )
        }}
      </Loaded>
      {adding && (
        <CategoryDialog
          month={month}
          initialType={adding}
          onClose={() => setAdding(null)}
        />
      )}
      {opened && (
        <CategoryDialog
          month={month}
          category={opened}
          onClose={() => setOpened(null)}
        />
      )}
    </>
  )
}

type ListProps = Props & {
  categories: readonly Category[]
  onOpen: (category: Category) => void
}

function CategoryList({ categories, month, onOpen }: ListProps) {
  return (
    <ul className={styles.list}>
      {categories.map((category) => (
        <li key={category.id}>
          <CategoryRow
            category={category}
            month={month}
            onOpen={() => onOpen(category)}
          />
        </li>
      ))}
    </ul>
  )
}

type RowProps = Props & { category: Category; onOpen: () => void }

function CategoryRow({ category, month, onOpen }: RowProps) {
  const { name, default_scope, budgets, is_taxable } = category
  const planned = budgetIn(budgets, month)
  const source = sources.find(({ value }) => value === category.income_source)
  const details = [
    source?.label,
    is_taxable && 'Taxable',
    default_scope && (default_scope === 'business' ? 'Business' : 'Private'),
    // So it is clear which amounts nobody has looked at yet.
    category.type === 'variable' &&
      isCopied(budgets, month) &&
      `Same as ${nameOfMonth(shiftMonth(month, -1))}`,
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
      {planned !== null && (
        <span className={styles.end}>{formatEuro(planned)}</span>
      )}
    </button>
  )
}
