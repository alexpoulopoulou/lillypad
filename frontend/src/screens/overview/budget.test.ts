import { expect, test } from 'vitest'
import type { Schema } from '../../api/types.ts'
import { type Column, makeRows, sortRows } from './budget.ts'

const make = (
  name: string | null,
  actual: number,
  group: string | null = null,
  planned = 10,
): Schema<'BudgetCategory'> => ({
  category_id: name,
  name,
  group,
  planned,
  actual,
  remaining: planned - actual,
  has_spending: actual > 0,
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
  const sorted = sortRows(makeRows(categories, true), column, isDescending)

  expect(sorted.map(({ name }) => name)).toEqual(names)
})

test('puts categories under their group, with the sum', () => {
  const grouped = [
    make('Cinema', 2, 'Fun'),
    make('Books', 7, 'Fun'),
    make('Games', 0, 'Fun'),
    make('Music', 0, 'Fun', 0),
    make('Trips', 0, 'Travel', 0),
    make('Rent', 20),
  ]
  const names = (showsAll: boolean) =>
    sortRows(makeRows(grouped, showsAll), 'actual', true).map((row) => [
      row.name,
      ...(row.rows ?? []).map(({ name }) => name),
    ])

  expect(names(true)).toEqual([
    ['Rent'],
    ['Fun', 'Books', 'Cinema', 'Games', 'Music'],
    ['Travel', 'Trips'],
  ])
  expect(names(false)).toEqual([['Rent'], ['Fun', 'Books', 'Cinema', 'Games']])
  expect(makeRows(grouped, false)[0]).toMatchObject({
    planned: 30,
    actual: 9,
    remaining: 21,
  })
})
