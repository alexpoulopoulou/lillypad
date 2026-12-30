import { fireEvent, screen, waitFor } from '@testing-library/react'
import { beforeEach, expect, test, vi } from 'vitest'
import { openPage } from '../../api/openPage.ts'
import { balances } from '../../test/answers.ts'
import { answer, refuse } from '../../test/fakeApi.ts'
import { renderApp } from '../../test/renderApp.tsx'
import { Accounts } from './Accounts.tsx'

vi.mock('../../api/openPage.ts')

const BANKS = '/api/v1/bank/banks'
const LINK = '/api/v1/bank/link'

const banks = [
  { name: 'Test Bank', country: 'GR', psu_types: ['personal', 'business'] },
  { name: 'Firm Bank', country: 'GR', psu_types: ['business'] },
]

beforeEach(() => {
  vi.mocked(openPage).mockClear()
  answer('get', '/api/v1/balances', { ...balances, accounts: [] })
})

const choose = (label: string, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } })
const click = (name: string) =>
  fireEvent.click(screen.getByRole('button', { name }))

test('opens the page of the chosen bank', async () => {
  const lists = answer('get', BANKS, banks)
  const requests = answer('post', LINK, { url: 'https://bank.example/start' })
  renderApp(<Accounts />)

  click('Link a bank')
  choose('Country', 'FI')
  await waitFor(() => expect(lists[lists.length - 1].url).toMatch(/=FI$/))
  await screen.findByLabelText('Bank')
  choose('Bank', 'Test Bank')
  choose('Kind of customer', 'business')
  click('Go to the bank')

  await waitFor(() =>
    expect(openPage).toHaveBeenCalledWith('https://bank.example/start'),
  )
  expect(await requests[0].json()).toEqual({
    bank: 'Test Bank',
    country: 'FI',
    customer_type: 'business',
  })
})

test('does not ask for the kind of customer if there is only one', async () => {
  answer('get', BANKS, banks)
  const requests = answer('post', LINK, { url: 'https://bank.example' })
  renderApp(<Accounts />)

  click('Link a bank')
  await screen.findByLabelText('Bank')
  choose('Bank', 'Firm Bank')
  expect(screen.queryByLabelText('Kind of customer')).not.toBeInTheDocument()
  click('Go to the bank')

  await waitFor(() => expect(requests).toHaveLength(1))
  expect(await requests[0].json()).toMatchObject({ customer_type: 'business' })
})

test('says when the bank can not be opened', async () => {
  answer('get', BANKS, banks)
  refuse('post', LINK, 502, 'No answer.')
  renderApp(<Accounts />)

  click('Link a bank')
  await screen.findByLabelText('Bank')
  choose('Bank', 'Test Bank')
  click('Go to the bank')

  expect(await screen.findByRole('alert')).toHaveTextContent('No answer.')
  expect(openPage).not.toHaveBeenCalled()
})

test('says when the backend has no bank settings', async () => {
  refuse('get', BANKS, 503, 'Bank linking is not set up on the server.')
  renderApp(<Accounts />)

  click('Link a bank')

  expect(await screen.findByRole('alert')).toHaveTextContent('not set up')
})

test('says that the bank is linked', () => {
  renderApp(<Accounts />, '/?linked=true')

  expect(screen.getByText(/^The bank is linked\./)).toBeInTheDocument()
})

test.each([
  ['expired', 'took too long'],
  ['refused', 'didn’t give access'],
  ['no_account', 'no account in euros'],
  ['unavailable', 'can’t be reached'],
])('says why it was not linked: %s', (code, message) => {
  renderApp(<Accounts />, `/?error=${code}`)

  expect(screen.getByRole('alert')).toHaveTextContent(message)
})

test('ignores a code that it does not know', () => {
  renderApp(<Accounts />, '/?error=Call+this+number')

  expect(screen.queryByRole('alert')).not.toBeInTheDocument()
})

test('links a bank again when its access ends', async () => {
  answer('get', BANKS, banks)
  const requests = answer('post', LINK, { url: 'https://bank.example' })
  const [daily, studio] = balances.accounts
  const valid_until = '2020-01-05T10:00:00Z'
  answer('get', '/api/v1/balances', {
    ...balances,
    accounts: [
      {
        ...daily,
        scope: 'business',
        consent: { status: 'expired', valid_until },
      },
      studio,
    ],
  })
  renderApp(<Accounts />)

  // The other bank is healthy.
  fireEvent.click(await screen.findByRole('button', { name: 'Link again' }))
  expect(await screen.findByLabelText('Bank')).toHaveValue('Test Bank')
  expect(screen.getByRole('dialog')).toHaveTextContent('keep their names')
  click('Go to the bank')

  await waitFor(() => expect(requests).toHaveLength(1))
  expect(await requests[0].json()).toEqual({
    bank: 'Test Bank',
    country: 'GR',
    customer_type: 'business',
  })
})
