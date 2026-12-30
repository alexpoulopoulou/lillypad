import { expect, test } from 'vitest'
import type { Schema } from '../../api/types.ts'
import { type Column, nameOf, sortCategories } from './budget.ts'

const make = (
  name: string | null,
  actual: number,
): Schema<'BudgetCategory'> => ({
  category_id: name,
  name,
  planned: 0,
  actual,
  remaining: -actual,
  has_spending: true,
})

const categories = [make('rent', 5), make(null, 9), make('Books', 5)]

test.each<[Column, boolean, string[]]>([
  ['name', false, ['Books', 'rent', 'Uncategorised']],
  ['name', true, ['Uncategorised', 'rent', 'Books']],
  // The two equal amounts stay from A to Z.
  ['actual', false, ['Books', 'rent', 'Uncategorised']],
  ['actual', true, ['Uncategorised', 'Books', 'rent']],
  ['remaining', false, ['Uncategorised', 'Books', 'rent']],
])('sorts by %s, descending: %s', (column, isDescending, names) => {
  const sorted = sortCategories(categories, column, isDescending)

  expect(sorted.map(nameOf)).toEqual(names)
})
