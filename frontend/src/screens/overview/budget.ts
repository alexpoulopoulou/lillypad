import type { Schema } from '../../api/types.ts'

type Category = Schema<'BudgetCategory'>

export type Column = 'name' | 'planned' | 'actual' | 'remaining'

/** A line of the table: a category, or a group with the sum of its own. */
export type Row = Schema<'BudgetTotal'> & {
  name: string
  /** `null` for a group and for the expenses without a category. */
  category_id: string | null
  /** What is in a group. Only a group has this. */
  rows?: Row[]
}

/** Tells if a category has anything to show: a budget or spending. */
export function isInUse({ planned, has_spending }: Category): boolean {
  return planned !== 0 || has_spending
}

/**
 * Puts the categories under their groups. The sum of a group always has all of
 * its categories, also the ones that are hidden.
 */
export function makeRows(
  categories: readonly Category[],
  showsAll: boolean,
): Row[] {
  const isShown = (category: Category) => showsAll || isInUse(category)
  const groups = Map.groupBy(categories, ({ group }) => group)
  return Array.from(groups).flatMap(([group, inside]): Row[] => {
    const rows = inside.filter(isShown).map(toRow)
    if (group === null || rows.length === 0) return rows
    const sum = (column: 'planned' | 'actual' | 'remaining') =>
      inside.reduce((total, category) => total + category[column], 0)
    return [
      {
        name: group,
        category_id: null,
        planned: sum('planned'),
        actual: sum('actual'),
        remaining: sum('remaining'),
        rows,
      },
    ]
  })
}

function toRow({
  name,
  category_id,
  planned,
  actual,
  remaining,
}: Category): Row {
  // Only the expenses without a category have no name.
  const text = name ?? 'Uncategorised'
  return { name: text, category_id, planned, actual, remaining }
}

/**
 * Sorts the rows, and the ones in each group. Equal amounts are always from A
 * to Z, in both directions.
 */
export function sortRows(
  rows: readonly Row[],
  column: Column,
  isDescending: boolean,
): Row[] {
  const direction = isDescending ? -1 : 1
  return rows
    .toSorted((a, b) => {
      const byName = a.name.localeCompare(b.name, 'en')
      if (column === 'name') return direction * byName
      return direction * (a[column] - b[column]) || byName
    })
    .map((row) =>
      row.rows
        ? { ...row, rows: sortRows(row.rows, column, isDescending) }
        : row,
    )
}
