import { fireEvent, screen, waitFor } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import type { Schema } from '../../api/types.ts'
import { categories, rule, suggestion } from '../../test/answers.ts'
import { answer, refuse } from '../../test/fakeApi.ts'
import { renderApp } from '../../test/renderApp.tsx'
import { RuleOffer } from './RuleOffer.tsx'

const URL = '/api/v1/rules'

function open(changes: Partial<Schema<'RuleSuggestion'>> = {}) {
  const onDone = vi.fn()
  const { container } = renderApp(
    <RuleOffer
      suggestion={{ ...suggestion, ...changes }}
      names={{ categories, accounts: [] }}
      onDone={onDone}
    />,
  )
  return { container, onDone }
}

const type = (value: string) =>
  fireEvent.change(screen.getByLabelText('Text to look for'), {
    target: { value },
  })
const click = (name: string) =>
  fireEvent.click(screen.getByRole('button', { name }))

test('saves the rule', async () => {
  const requests = answer('post', URL, rule)
  const { container, onDone } = open({ match_count: 0 })
  expect(container).toHaveTextContent('Always use “Books” for these?')
  expect(container).toHaveTextContent('No other uncategorised transaction')

  click('Save rule')

  await waitFor(() => expect(onDone).toHaveBeenCalled())
  expect(await requests[0].json()).toEqual({
    field: 'counterparty',
    pattern: 'Corner Bookshop',
    category_id: categories[0].id,
    scope: null,
  })
})

test('can change the text', async () => {
  const requests = answer('post', URL, rule)
  const { container } = open()
  expect(container).toHaveTextContent('3 other uncategorised transactions')

  type('Bookshop')
  // Nobody knows how many have the new text.
  expect(container).not.toHaveTextContent('other uncategorised')
  click('Save rule')

  await waitFor(() => expect(requests).toHaveLength(1))
  expect(await requests[0].json()).toMatchObject({ pattern: 'Bookshop' })
})

test('can say no', () => {
  const { onDone } = open()

  click('No, thanks')

  expect(onDone).toHaveBeenCalled()
})

test('says when saving failed', async () => {
  refuse('post', URL, 422, "The pattern can't be empty.")
  const { onDone } = open()

  type('-')
  click('Save rule')

  expect(await screen.findByRole('alert')).toHaveTextContent('be empty')
  expect(onDone).not.toHaveBeenCalled()
})

const APPLY = '/api/v1/rules/{rule_id}/apply'

async function save() {
  answer('post', URL, rule)
  const { container, onDone } = open()
  click('Save rule')
  await screen.findByRole('heading', { name: 'The rule is saved' })
  expect(onDone).not.toHaveBeenCalled()
  return { container, onDone }
}

test.each([
  [3, '3 transactions now have a category.'],
  [1, '1 transaction now has a category.'],
])('applies the rule to %i earlier transactions', async (changed, message) => {
  const requests = answer('post', APPLY, { changed })
  const { onDone } = await save()

  click('Apply it to them')

  expect(await screen.findByText(message)).toBeInTheDocument()
  expect(requests[0].url).toContain(rule.id)
  click('Continue')
  expect(onDone).toHaveBeenCalled()
})

test('can leave earlier transactions as they are', async () => {
  const { onDone } = await save()

  click('Not now')

  expect(onDone).toHaveBeenCalled()
})

test('says when applying failed', async () => {
  refuse('post', APPLY, 404, 'The rule does not exist.')
  await save()

  click('Apply it to them')

  expect(await screen.findByRole('alert')).toHaveTextContent('does not exist')
})
