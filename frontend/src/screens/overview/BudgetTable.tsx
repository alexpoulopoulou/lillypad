import { Fragment, useState } from 'react'
import { Link } from 'react-router'
import type { Schema } from '../../api/types.ts'
import { type Cents, formatEuro } from '../../format/money.ts'
import { writeFilters } from '../transactions/filters.ts'
import { type Column, makeRows, type Row, sortRows } from './budget.ts'
import styles from './BudgetTable.module.css'

// A few euros over the budget aren't worth a warning.
const TOLERANCE: Cents = 1000

const columns: { id: Column; label: string }[] = [
  { id: 'name', label: 'Category' },
  { id: 'planned', label: 'Planned' },
  { id: 'actual', label: 'Actual' },
  { id: 'remaining', label: 'Remaining' },
]

type Props = {
  budget: Schema<'Budget'>
  period: Pick<Schema<'PeriodInfo'>, 'first_day' | 'last_day'>
}

/**
 * What was planned and spent in each category. A group shows the sum of its
 * categories, and opens to show them. The ones without spending are
 * hidden at first, but the total always has their budgets.
 */
export function BudgetTable({ budget, period }: Props) {
  const [column, setColumn] = useState<Column>('name')
  const [isDescending, setIsDescending] = useState(false)
  const [showsAll, setShowsAll] = useState(false)
  const spent = budget.categories.filter((category) => category.has_spending)
  const hiddenCount = budget.categories.length - spent.length
  const rows = sortRows(
    makeRows(budget.categories, showsAll),
    column,
    isDescending,
  )
  const [open, setOpen] = useState<readonly string[]>([])
  const toggle = (name: string) =>
    setOpen(
      open.includes(name)
        ? open.filter((item) => item !== name)
        : [...open, name],
    )

  const categoryRow = (row: Row, className?: string) => (
    <tr key={row.category_id ?? 'uncategorised'} className={className}>
      <th scope="row">
        <Link to={`/transactions?${filterBy(row, period)}`}>{row.name}</Link>
      </th>
      <Amounts of={row} />
    </tr>
  )

  const sortBy = (next: Column) => {
    setColumn(next)
    // Names start with A, and amounts with the largest one.
    setIsDescending(next === column ? !isDescending : next !== 'name')
  }

  return (
    <>
      <div className={styles.scroll}>
        <table className={styles.table}>
          <thead>
            <tr>
              {columns.map(({ id, label }) => {
                const direction = isDescending ? 'descending' : 'ascending'
                return (
                  <th
                    key={id}
                    scope="col"
                    aria-sort={id === column ? direction : undefined}
                  >
                    <button type="button" onClick={() => sortBy(id)}>
                      {label}
                      {id === column && (
                        <span aria-hidden> {isDescending ? '↓' : '↑'}</span>
                      )}
                    </button>
                  </th>
                )
              })}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => {
              if (!row.rows) return categoryRow(row)
              const isOpen = open.includes(row.name)
              return (
                <Fragment key={`group ${row.name}`}>
                  <tr>
                    <th scope="row">
                      <button
                        type="button"
                        className={styles.group}
                        aria-expanded={isOpen}
                        onClick={() => toggle(row.name)}
                      >
                        <span aria-hidden className={styles.arrow}>
                          ›
                        </span>
                        {row.name}
                      </button>
                    </th>
                    <Amounts of={row} />
                  </tr>
                  {isOpen &&
                    row.rows.map((inside) =>
                      categoryRow(inside, styles.inside),
                    )}
                </Fragment>
              )
            })}
          </tbody>
          <tfoot>
            <tr>
              <th scope="row">Total</th>
              <Amounts of={budget.total} />
            </tr>
          </tfoot>
        </table>
      </div>
      {hiddenCount > 0 && (
        <button
          type="button"
          className={styles.showAll}
          onClick={() => setShowsAll(!showsAll)}
        >
          {showsAll
            ? 'Hide categories without spending'
            : `Show all (${hiddenCount} without spending)`}
        </button>
      )}
    </>
  )
}

/** The transactions behind a row. */
function filterBy(
  { category_id }: Pick<Row, 'category_id'>,
  { first_day, last_day }: Props['period'],
): string {
  const days = { from: first_day, to: last_day }
  return writeFilters(
    category_id ? { category_id, ...days } : { uncategorised: true, ...days },
  ).toString()
}

function Amounts({ of }: { of: Schema<'BudgetTotal'> }) {
  const isOverspent = of.remaining < -TOLERANCE
  return (
    <>
      <td>{format(of.planned)}</td>
      <td>{format(of.actual)}</td>
      <td className={isOverspent ? styles.overspent : undefined}>
        {format(of.remaining)}
      </td>
    </>
  )
}

/** The title of the card has the symbol. */
function format(cents: Cents): string {
  return formatEuro(cents, { alwaysShowCents: true, symbol: false })
}
