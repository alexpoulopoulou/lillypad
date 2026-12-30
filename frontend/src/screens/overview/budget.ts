import type { Schema } from '../../api/types.ts'

type Category = Schema<'BudgetCategory'>

export type Column = 'name' | 'planned' | 'actual' | 'remaining'

/** Only the expenses without a category have no name. */
export function nameOf({ name }: Category): string {
  return name ?? 'Uncategorised'
}

/** Equal amounts are always from A to Z, in both directions. */
export function sortCategories(
  categories: readonly Category[],
  column: Column,
  isDescending: boolean,
): Category[] {
  const direction = isDescending ? -1 : 1
  return categories.toSorted((a, b) => {
    const byName = nameOf(a).localeCompare(nameOf(b), 'en')
    if (column === 'name') return direction * byName
    return direction * (a[column] - b[column]) || byName
  })
}
