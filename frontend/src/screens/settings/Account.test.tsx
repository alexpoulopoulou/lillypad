import { fireEvent, screen, waitFor } from '@testing-library/react'
import { beforeEach, expect, test, vi } from 'vitest'
import { App } from '../../App.tsx'
import { settings, transactions } from '../../test/answers.ts'
import { answer, refuse } from '../../test/fakeApi.ts'
import { renderApp } from '../../test/renderApp.tsx'
import { saveFile } from './saveFile.ts'

vi.mock('./saveFile.ts')

const route = '/api/v1/transactions/export'

beforeEach(() => {
  vi.mocked(saveFile).mockClear()
  answer('get', '/api/v1/settings', settings)
  answer('get', '/api/v1/user', { email: 'me@example.com' })
})

async function open(total = 3) {
  const counts = answer('get', '/api/v1/transactions', {
    ...transactions,
    total,
  })
  renderApp(<App />, '/settings/account')
  await screen.findByText(total === 1 ? '1 transaction' : /^\d+ transactions$/)
  return counts
}

const fill = (label: string, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } })
const download = () =>
  fireEvent.click(screen.getByRole('button', { name: 'Download for Excel' }))

test('shows who is signed in', async () => {
  await open()

  expect(await screen.findByText('me@example.com')).toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Sign out' })).toBeInTheDocument()
})

test('downloads everything', async () => {
  await open(1)
  const requests = answer('get', route, 'file' as never)

  download()

  await waitFor(() => expect(saveFile).toHaveBeenCalledOnce())
  expect(vi.mocked(saveFile).mock.calls[0][1]).toBe(
    'lillypad-transactions.xlsx',
  )
  expect(new URL(requests[0].url).search).toBe('')
})

test('downloads a period and a scope, and counts them first', async () => {
  const counts = await open()
  const requests = answer('get', route, 'file' as never)

  fill('From', '2026-01-01')
  fill('To', '2026-03-31')
  fill('Scope', 'business')
  const query = 'from=2026-01-01&to=2026-03-31&scope=business'
  await waitFor(() => expect(counts.at(-1)?.url).toContain(query))
  download()

  await waitFor(() => expect(saveFile).toHaveBeenCalledOnce())
  expect(requests[0].url).toContain(query)
})

test('does not download a reversed period', async () => {
  await open()

  fill('From', '2026-03-31')
  fill('To', '2026-01-01')
  download()

  expect(screen.getByLabelText('To')).toHaveAccessibleDescription(
    'The last day is before the first one.',
  )
  expect(screen.queryByText(/^\d+ transactions$/)).not.toBeInTheDocument()
})

test('says when the download failed', async () => {
  await open()
  refuse('get', route, 500, 'It failed.')

  download()

  expect(await screen.findByRole('alert')).toHaveTextContent('It failed.')
  expect(saveFile).not.toHaveBeenCalled()
})
