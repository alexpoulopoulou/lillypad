import { fireEvent, screen, waitFor } from '@testing-library/react'
import { beforeEach, expect, test } from 'vitest'
import { categories, rule } from '../../test/answers.ts'
import { answer, refuse } from '../../test/fakeApi.ts'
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

const type = (label: string, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } })
const click = (name: string | RegExp) =>
  fireEvent.click(screen.getByRole('button', { name }))
const waitForClosing = () =>
  waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())

const textsOf = (items: HTMLElement[]) => items.map((item) => item.textContent)

test('shows the rules in their order', async () => {
  renderApp(<Rules />)

  expect(textsOf(await screen.findAllByRole('listitem'))).toEqual([
    '“Corner Bookshop” in the name of the other sideBooks↑↓',
    '“Landlord” in any of their textsRent · Private↑↓',
  ])
  expect(screen.getByText(/first rule that matches/)).toBeInTheDocument()
})

test('says when there are none', async () => {
  answer('get', URL, [])
  renderApp(<Rules />)

  expect(await screen.findByText('No rules yet.')).toBeInTheDocument()
})

const ONE = '/api/v1/rules/{rule_id}'

test('adds a rule', async () => {
  const requests = answer('post', URL, rule)
  renderApp(<Rules />)
  await screen.findAllByRole('listitem')

  click('Add rule')
  type('Text to look for', 'Bakery')
  type('Where', 'description')
  type('Category', rent.id)
  type('Scope', 'business')
  click('Save')

  await waitForClosing()
  expect(await requests[0].json()).toEqual({
    pattern: 'Bakery',
    field: 'description',
    category_id: rent.id,
    scope: 'business',
  })
})

test('changes a rule', async () => {
  const requests = answer('put', ONE, rule)
  renderApp(<Rules />)
  await screen.findAllByRole('listitem')

  click(/^“Landlord”/)
  type('Scope', '')
  click('Save')

  await waitForClosing()
  expect(requests[0].url).toContain(second.id)
  expect(await requests[0].json()).toEqual({
    pattern: 'Landlord',
    field: 'any',
    category_id: rent.id,
    scope: null,
  })
})

test('says when the text is refused', async () => {
  refuse('put', ONE, 422, "The pattern can't be empty.")
  renderApp(<Rules />)
  await screen.findAllByRole('listitem')

  click(/^“Landlord”/)
  type('Text to look for', '-')
  click('Save')

  expect(await screen.findByRole('alert')).toHaveTextContent('be empty')
  expect(screen.getByLabelText('Text to look for')).toHaveValue('-')
})

test('asks for categories first', async () => {
  answer('get', '/api/v1/categories', [])
  answer('get', URL, [])
  renderApp(<Rules />)

  expect(
    await screen.findByRole('link', { name: 'Add categories' }),
  ).toBeInTheDocument()
})

test('deletes a rule after asking', async () => {
  const requests = answer('delete', ONE, undefined)
  renderApp(<Rules />)
  await screen.findAllByRole('listitem')

  click(/^“Landlord”/)
  click('Delete')
  expect(screen.getByRole('dialog')).toHaveTextContent('category keep it')
  expect(requests).toHaveLength(0)
  click('Delete')

  await waitForClosing()
  expect(requests[0].url).toContain(second.id)
})

test('can keep a rule', async () => {
  renderApp(<Rules />)
  await screen.findAllByRole('listitem')

  click(/^“Landlord”/)
  click('Delete')
  click('Keep it')

  expect(screen.getByLabelText('Text to look for')).toHaveValue('Landlord')
})

const ORDER = '/api/v1/rules/order'
const patterns = () =>
  textsOf(screen.getAllByRole('listitem')).map(
    (text) => /“(.*)”/.exec(text ?? '')?.[1],
  )

test('moves a rule', async () => {
  const requests = answer('put', ORDER, [second, rule])
  renderApp(<Rules />)
  await screen.findAllByRole('listitem')

  answer('get', URL, [second, rule])
  click('Move “Landlord” up')

  await waitFor(() =>
    expect(patterns()).toEqual(['Landlord', 'Corner Bookshop']),
  )
  expect(
    screen.getByRole('button', { name: 'Move “Landlord” up' }),
  ).toHaveFocus()
  await waitFor(() => expect(requests).toHaveLength(1))
  expect(await requests[0].json()).toEqual({ rule_ids: [second.id, rule.id] })
})

test('has nowhere to move the first rule up, or the last one down', async () => {
  const requests = answer('put', ORDER, [])
  renderApp(<Rules />)
  await screen.findAllByRole('listitem')

  for (const name of ['Move “Corner Bookshop” up', 'Move “Landlord” down']) {
    expect(screen.getByRole('button', { name })).toHaveAttribute(
      'aria-disabled',
      'true',
    )
    click(name)
  }

  expect(patterns()).toEqual(['Corner Bookshop', 'Landlord'])
  expect(requests).toHaveLength(0)
})

test('goes back to the old order when saving failed', async () => {
  refuse('put', ORDER, 422, 'It failed.')
  renderApp(<Rules />)
  await screen.findAllByRole('listitem')

  click('Move “Corner Bookshop” down')

  expect(await screen.findByRole('alert')).toHaveTextContent('It failed.')
  expect(patterns()).toEqual(['Corner Bookshop', 'Landlord'])
})
