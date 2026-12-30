import { screen } from '@testing-library/react'
import { beforeEach, expect, test } from 'vitest'
import { categories, rule } from '../../test/answers.ts'
import { answer } from '../../test/fakeApi.ts'
import { renderApp } from '../../test/renderApp.tsx'
import { Rules } from './Rules.tsx'

const URL = '/api/v1/rules'

const [, rent] = categories
const second = {
  id: '00000000-0000-4000-8000-000000000032',
  field: 'any' as const,
  pattern: 'Landlord',
  category_id: rent.id,
  scope: 'private' as const,
}

beforeEach(() => {
  answer('get', '/api/v1/categories', categories)
  answer('get', URL, [rule, second])
})

const textsOf = (items: HTMLElement[]) => items.map((item) => item.textContent)

test('shows the rules in their order', async () => {
  renderApp(<Rules />)

  expect(textsOf(await screen.findAllByRole('listitem'))).toEqual([
    '“Corner Bookshop” in the name of the other sideBooks',
    '“Landlord” in any of their textsRent · Private',
  ])
  expect(screen.getByText(/first rule that matches/)).toBeInTheDocument()
})

test('says when there are none', async () => {
  answer('get', URL, [])
  renderApp(<Rules />)

  expect(await screen.findByText('No rules yet.')).toBeInTheDocument()
})
