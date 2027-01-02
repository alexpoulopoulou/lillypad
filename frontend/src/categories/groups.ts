import type { Schema } from '../api/types.ts'

type Category = Schema<'CategoryItem'>

export type Group = { name: string; categories: Category[] }

/**
 * Puts the categories under their broad names, from A to Z. After those are the
 * expenses without a group, and then the income. Nothing is empty.
 */
export function groupCategories(categories: readonly Category[]): Group[] {
  const groups = Map.groupBy(categories, ({ group }) => group?.name)
  const loose = groups.get(undefined) ?? []
  groups.delete(undefined)
  const named = Array.from(groups, ([name = '', categories]) => ({
    name,
    categories,
  })).toSorted((a, b) => a.name.localeCompare(b.name, 'en'))
  return [
    ...named,
    {
      name: named.length > 0 ? 'Without a group' : 'Expenses',
      categories: loose.filter(({ type }) => type !== 'income'),
    },
    {
      name: 'Income',
      categories: loose.filter(({ type }) => type === 'income'),
    },
  ].filter(({ categories }) => categories.length > 0)
}

/** The choices for a field where you choose a category. */
export function categoryOptions(categories: readonly Category[]) {
  return groupCategories(categories).flatMap((group) =>
    group.categories.map(({ id, name }) => ({
      value: id,
      label: name,
      group: group.name,
    })),
  )
}
