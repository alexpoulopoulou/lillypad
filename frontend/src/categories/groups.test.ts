import { expect, test } from 'vitest'
import { categories } from '../test/answers.ts'
import { categoryOptions, groupCategories } from './groups.ts'

const [books, rent, salary] = categories
const fun = { id: 'fun', name: 'Fun' }
const home = { id: 'home', name: 'Home' }

const names = (items: typeof categories) =>
  groupCategories(items).map(({ name, categories }) => [
    name,
    ...categories.map((category) => category.name),
  ])

test('puts categories under their groups, and income last', () => {
  expect(
    names([salary, { ...rent, group: home }, { ...books, group: fun }]),
  ).toEqual([
    ['Fun', 'Books'],
    ['Home', 'Rent'],
    ['Income', 'Salary'],
  ])
  expect(names([books, { ...rent, group: home }])).toEqual([
    ['Home', 'Rent'],
    ['Without a group', 'Books'],
  ])
  expect(names(categories)).toEqual([
    ['Expenses', 'Books', 'Rent'],
    ['Income', 'Salary'],
  ])
})

test('makes choices with the name of the group', () => {
  expect(categoryOptions([{ ...books, group: fun }])).toEqual([
    { value: books.id, label: 'Books', group: 'Fun' },
  ])
})
