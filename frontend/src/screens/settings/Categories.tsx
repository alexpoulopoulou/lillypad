import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { categoriesQuery, groupsQuery } from '../../api/queries.ts'
import type { Schema } from '../../api/types.ts'
import { groupCategories } from '../../categories/groups.ts'
import { Button } from '../../components/Button.tsx'
import { Card } from '../../components/Card.tsx'
import { Loaded } from '../../components/Loaded.tsx'
import { Empty } from '../../components/States.tsx'
import type { BudgetMonth } from './budgets.ts'
import { CategoryDialog } from './CategoryDialog.tsx'
import { CategoryRow } from './CategoryRow.tsx'
import { sources, types } from './categoryTypes.ts'
import { GroupDialog } from './GroupDialog.tsx'
import styles from './List.module.css'
import { SettingsPage } from './SettingsPage.tsx'
import { useMonth } from './useMonth.ts'

type Category = Schema<'CategoryItem'>

type Group = Schema<'CategoryGroupItem'>

/** What is open: a form for a category or for a group, new or not. */
type Opened =
  | { category?: Category; type?: Category['type']; group?: Group }
  | { groupToChange: Group | null }

/** The map of the categories: the groups, and what is in each one. */
export function Categories() {
  return (
    <SettingsPage title="Categories">
      <Loaded query={useMonth()}>
        {(month) => <CategoryMap month={month} />}
      </Loaded>
    </SettingsPage>
  )
}

function CategoryMap({ month }: { month: BudgetMonth }) {
  const groups = useQuery(groupsQuery)
  const query = useQuery(categoriesQuery)
  const [opened, setOpened] = useState<Opened | null>(null)
  const close = () => setOpened(null)

  const list = (categories: readonly Category[]) => (
    <ul className={styles.list}>
      {categories.map((category) => (
        <li key={category.id}>
          <CategoryRow
            category={category}
            details={describe(category)}
            onOpen={() => setOpened({ category })}
          />
        </li>
      ))}
    </ul>
  )

  return (
    <>
      <Loaded query={groups}>
        {(groups) => (
          <Loaded query={query} className={styles.groups}>
            {(categories) => {
              const income = categories.filter(({ type }) => type === 'income')
              const loose = groupCategories(
                categories.filter(
                  ({ type, group }) => type !== 'income' && group === null,
                ),
              )
              return (
                <>
                  <section className={styles.cards}>
                    <div className={styles.head}>
                      <h2>Expenses</h2>
                      <div className={styles.buttons}>
                        <Button
                          look="quiet"
                          onClick={() => setOpened({ groupToChange: null })}
                        >
                          Add group
                        </Button>
                        <Button onClick={() => setOpened({ type: 'variable' })}>
                          Add expense category
                        </Button>
                      </div>
                    </div>
                    {groups.length === 0 && loose.length === 0 && (
                      <Empty message="Nothing here yet. Start with a group such as Home, and put rent in it." />
                    )}
                    {groups.map((group) => {
                      const inside = categories.filter(
                        (category) => category.group?.id === group.id,
                      )
                      return (
                        <Card key={group.id}>
                          <div className={styles.groupHead}>
                            <h3>{group.name}</h3>
                            <div className={styles.links}>
                              <button
                                type="button"
                                aria-haspopup="dialog"
                                aria-label={`Add to ${group.name}`}
                                onClick={() =>
                                  setOpened({ type: 'variable', group })
                                }
                              >
                                Add
                              </button>
                              <button
                                type="button"
                                aria-haspopup="dialog"
                                aria-label={`Edit ${group.name}`}
                                onClick={() =>
                                  setOpened({ groupToChange: group })
                                }
                              >
                                Edit
                              </button>
                            </div>
                          </div>
                          {inside.length > 0 ? (
                            list(inside)
                          ) : (
                            <p className={styles.nothing}>Nothing in it yet.</p>
                          )}
                        </Card>
                      )
                    })}
                    {loose.map(({ categories }) => (
                      <Card
                        key="loose"
                        title={
                          groups.length > 0 ? 'Without a group' : undefined
                        }
                        level={3}
                      >
                        {list(categories)}
                      </Card>
                    ))}
                  </section>
                  <section className={styles.cards}>
                    <div className={styles.head}>
                      <h2>Income</h2>
                      <Button onClick={() => setOpened({ type: 'income' })}>
                        Add income category
                      </Button>
                    </div>
                    {income.length > 0 ? (
                      <Card>{list(income)}</Card>
                    ) : (
                      <Empty message="No income categories yet, such as a salary." />
                    )}
                  </section>
                </>
              )
            }}
          </Loaded>
        )}
      </Loaded>
      {opened &&
        ('groupToChange' in opened ? (
          <GroupDialog
            group={opened.groupToChange ?? undefined}
            onClose={close}
          />
        ) : (
          <CategoryDialog
            month={month}
            category={opened.category}
            initialType={opened.type}
            initialGroup={opened.group}
            onClose={close}
          />
        ))}
    </>
  )
}

function describe(category: Category) {
  const { type, default_scope, income_source, is_taxable } = category
  return [
    type === 'income'
      ? sources.find(({ value }) => value === income_source)?.label
      : types.find(({ value }) => value === type)?.label,
    is_taxable && 'Taxable',
    default_scope && (default_scope === 'business' ? 'Business' : 'Private'),
  ]
}
