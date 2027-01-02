import { fireEvent, screen, waitFor } from '@testing-library/react'
import { Link } from 'react-router'
import { expect, test } from 'vitest'
import { memory } from '../test/answers.ts'
import { answer, refuse } from '../test/fakeApi.ts'
import { renderApp } from '../test/renderApp.tsx'
import { useRemember } from './useRemember.ts'

const URL = '/api/v1/rules/remember'
const FORGET = '/api/v1/rules/forget'

function Example() {
  const remember = useRemember()
  return (
    <>
      <button type="button" onClick={() => void remember('one', 'Books')}>
        Remember
      </button>
      <Link to="/elsewhere">Leave</Link>
    </>
  )
}

const click = (name: string) =>
  fireEvent.click(screen.getByRole('button', { name }))

async function remember() {
  renderApp(<Example />)
  click('Remember')
  return screen.findByRole('status')
}

test('says what it remembered, and can undo it', async () => {
  const requests = answer('post', URL, memory)
  const undone = answer('post', FORGET, undefined)

  expect(await remember()).toHaveTextContent(
    '“Corner Bookshop” will always be Books. 1 earlier transaction got it too.',
  )
  expect(await requests[0].json()).toEqual({ transaction_id: 'one' })
  click('Undo')

  expect(await screen.findByText(/^Undone/)).toBeInTheDocument()
  expect(await undone[0].json()).toEqual(memory.undo)
  expect(screen.queryByRole('button', { name: 'Undo' })).not.toBeInTheDocument()
})

test('goes away when you close it or leave the page', async () => {
  answer('post', URL, memory)
  await remember()
  click('Close')
  expect(screen.queryByRole('status')).not.toBeInTheDocument()

  click('Remember')
  await screen.findByRole('status')
  fireEvent.click(screen.getByRole('link', { name: 'Leave' }))
  expect(screen.queryByRole('status')).not.toBeInTheDocument()
})

test('says when there is no text to recognise', async () => {
  answer('post', URL, { rule: null, undo: null })

  expect(await remember()).toHaveTextContent('no text to recognise')
  expect(screen.queryByRole('button', { name: 'Undo' })).not.toBeInTheDocument()
})

test('says nothing when a rule does it already', async () => {
  const requests = answer('post', URL, { ...memory, undo: null })
  renderApp(<Example />)

  click('Remember')

  await waitFor(() => expect(requests).toHaveLength(1))
  expect(screen.queryByRole('status')).not.toBeInTheDocument()
})

test('says when it failed', async () => {
  refuse('post', URL, 500)
  expect(await remember()).toHaveTextContent('couldn’t be remembered')
})

test('says when it couldn’t be undone', async () => {
  answer('post', URL, memory)
  refuse('post', FORGET, 404, 'Rule not found.')
  const status = await remember()

  click('Undo')

  await waitFor(() => expect(status).toHaveTextContent('Rule not found.'))
})
