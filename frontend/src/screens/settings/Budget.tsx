import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router'
import { categoriesQuery } from '../../api/queries.ts'
import type { Schema } from '../../api/types.ts'
import { groupCategories } from '../../categories/groups.ts'
import { Card } from '../../components/Card.tsx'
import { Loaded } from '../../components/Loaded.tsx'
import { Empty } from '../../components/States.tsx'
import { type Cents, formatEuro } from '../../format/money.ts'
import {
  type BudgetMonth,
  budgetIn,
  isCopied,
  nameOfMonth,
  shiftMonth,
} from './budgets.ts'
import { CategoryDialog } from './CategoryDialog.tsx'
import { CategoryRow } from './CategoryRow.tsx'
import styles from './List.module.css'
import { SettingsPage } from './SettingsPage.tsx'
import { useMonth } from './useMonth.ts'

type Category = Schema<'CategoryItem'>

/** What is planned for each expense category in the running month. */
export function Budget() {
  return (
    <SettingsPage title="Budget">
      <Loaded query={useMonth()}>{(month) => <Budgets month={month} />}</Loaded>
    </SettingsPage>
  )
}

function Budgets({ month }: { month: BudgetMonth }) {
  const query = useQuery(categoriesQuery)
  const [opened, setOpened] = useState<Category | null>(null)
  const sum = (categories: readonly Category[]): Cents =>
    categories.reduce(
      (sum, { budgets }) => sum + (budgetIn(budgets, month) ?? 0),
      0,
    )

  return (
    <>
      <Loaded query={query} className={styles.cards}>
        {(categories) => {
          const expenses = categories.filter(({ type }) => type !== 'income')
          if (expenses.length === 0) {
            return (
              <Empty message="No expense categories yet, such as rent or groceries.">
                <Link to="/settings/categories">Add categories</Link>
              </Empty>
            )
          }
          return (
            <>
              <p className={styles.total}>
                You plan to spend <strong>{formatEuro(sum(expenses))}</strong>{' '}
                in {nameOfMonth(month)}
              </p>
              {groupCategories(expenses).map((group) => (
                <Card key={group.name}>
                  <div className={styles.groupHead}>
                    <h2>{group.name}</h2>{' '}
                    <span>{formatEuro(sum(group.categories))}</span>
                  </div>
                  <ul className={styles.list}>
                    {group.categories.map((category) => (
                      <li key={category.id}>
                        <CategoryRow
                          category={category}
                          details={[
                            category.type === 'fixed'
                              ? 'Every month'
                              : // So it is clear which ones nobody looked at yet.
                                isCopied(category.budgets, month) &&
                                `Same as ${nameOfMonth(shiftMonth(month, -1))}`,
                          ]}
                          amount={budgetIn(category.budgets, month)}
                          onOpen={() => setOpened(category)}
                        />
                      </li>
                    ))}
                  </ul>
                </Card>
              ))}
            </>
          )
        }}
      </Loaded>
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
