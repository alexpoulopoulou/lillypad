import { fireEvent, screen, waitFor } from '@testing-library/react'
import { beforeEach, expect, test, vi } from 'vitest'
import { openPage } from '../../api/openPage.ts'
import { App } from '../../App.tsx'
import { settings, transactions } from '../../test/answers.ts'
import { answer, refuse } from '../../test/fakeApi.ts'
import { renderApp } from '../../test/renderApp.tsx'

vi.mock('../../api/openPage.ts')

const route = '/api/v1/sheets/start'

beforeEach(() => {
  vi.mocked(openPage).mockClear()
  answer('get', '/api/v1/settings', settings)
  answer('get', '/api/v1/user', { email: 'me@example.com' })
})

async function open(total = 3, query = '') {
  const counts = answer('get', '/api/v1/transactions', {
    ...transactions,
    total,
  })
  renderApp(<App />, `/settings/account${query}`)
  await screen.findByText(total === 1 ? '1 transaction' : /^\d+ transactions$/)
  return counts
}

const fill = (label: string, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } })
const save = () =>
  fireEvent.click(screen.getByRole('button', { name: 'Save to Google Sheets' }))

test('shows who is signed in', async () => {
  await open()

  expect(await screen.findByText('me@example.com')).toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Sign out' })).toBeInTheDocument()
})

test('saves everything', async () => {
  await open(1)
  const requests = answer('post', route, { url: 'https://google.example' })

  save()

  await waitFor(() =>
    expect(openPage).toHaveBeenCalledWith('https://google.example'),
  )
  expect(await requests[0].json()).toEqual({})
})

test('saves a period and a scope, and counts them first', async () => {
  const counts = await open()
  const requests = answer('post', route, { url: 'https://google.example' })

  fill('From', '2026-01-01')
  fill('To', '2026-03-31')
  fill('Scope', 'business')
  const query = 'from=2026-01-01&to=2026-03-31&scope=business'
  await waitFor(() => expect(counts.at(-1)?.url).toContain(query))
  save()

  await waitFor(() => expect(requests).toHaveLength(1))
  expect(await requests[0].json()).toEqual({
    from: '2026-01-01',
    to: '2026-03-31',
    scope: 'business',
  })
})

test('does not save a reversed period', async () => {
  await open()

  fill('From', '2026-03-31')
  fill('To', '2026-01-01')
  save()

  expect(screen.getByLabelText('To')).toHaveAccessibleDescription(
    'The last day is before the first one.',
  )
  expect(screen.queryByText(/^\d+ transactions$/)).not.toBeInTheDocument()
})

test('says when it could not start', async () => {
  await open()
  refuse('post', route, 500, 'It failed.')

  save()

  expect(await screen.findByRole('alert')).toHaveTextContent('It failed.')
  expect(openPage).not.toHaveBeenCalled()
})

test('says what went wrong at Google', async () => {
  await open(3, '?error=disabled')

  expect(screen.getByRole('alert')).toHaveTextContent(
    'Enable the Google Drive API',
  )
})

test('never shows an unknown error from the address', async () => {
  await open(3, '?error=Call+this+number')

  expect(screen.queryByRole('alert')).not.toBeInTheDocument()
})

const press = (name: string) =>
  fireEvent.click(screen.getByRole('button', { name }))
const deleteAll = 'Delete transactions and accounts'

test('asks before it deletes everything', async () => {
  await open()

  press(deleteAll)
  expect(screen.getByRole('dialog')).toHaveTextContent(
    'This deletes all 3 transactions',
  )
  press('Keep it')

  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
})

test('deletes everything, and loads the figures again', async () => {
  const counts = await open()
  const requests = answer('delete', '/api/v1/data', { open_banks: [] })
  const before = counts.length

  press(deleteAll)
  press('Delete')

  expect(await screen.findByText(/are deleted\.$/)).toBeInTheDocument()
  expect(requests).toHaveLength(1)
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  expect(screen.queryByText(/couldn’t be ended/)).not.toBeInTheDocument()
  await waitFor(() => expect(counts.length).toBeGreaterThan(before))
})

test('names a bank that can still be read', async () => {
  await open()
  answer('delete', '/api/v1/data', { open_banks: ['First Bank'] })

  press(deleteAll)
  press('Delete')

  expect(
    await screen.findByText(/^The access to First Bank couldn’t be ended/),
  ).toBeInTheDocument()
})

test('keeps the question open when deleting failed', async () => {
  await open()
  refuse('delete', '/api/v1/data', 409, 'A sync is running.')

  press(deleteAll)
  press('Delete')

  expect(await screen.findByRole('alert')).toHaveTextContent(
    'A sync is running.',
  )
  expect(screen.getByRole('dialog')).toBeInTheDocument()
})
