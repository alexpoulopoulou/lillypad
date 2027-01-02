import { fireEvent, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { balances } from '../test/answers.ts'
import { answer, refuse } from '../test/fakeApi.ts'
import { renderApp } from '../test/renderApp.tsx'
import { Balances } from './Balances.tsx'

test('shows the total, the part for tax and the rest', async () => {
  answer('get', '/api/v1/balances', balances)
  const { container } = renderApp(<Balances />)
  expect(screen.getByText('Loading…')).toBeInTheDocument()

  await screen.findByRole('heading', { name: 'Total balance' })

  expect(container).toHaveTextContent(
    /Total balance5,000\s€Set aside for tax1,200.50\s€Yours to use3,799.50\s€Cash37.50\s€/,
  )
})

test('can try again after an error', async () => {
  refuse('get', '/api/v1/balances', 422, 'It failed.')
  renderApp(<Balances />)
  expect(await screen.findByRole('alert')).toHaveTextContent('It failed.')

  answer('get', '/api/v1/balances', balances)
  fireEvent.click(screen.getByRole('button', { name: 'Try again' }))

  expect(
    await screen.findByRole('heading', { name: 'Total balance' }),
  ).toBeInTheDocument()
})

test('has a card for each account', async () => {
  answer('get', '/api/v1/balances', balances)
  renderApp(<Balances />)

  expect(
    await screen.findByRole('heading', { name: 'Daily' }),
  ).toBeInTheDocument()
  expect(screen.getByRole('heading', { name: 'Studio' })).toBeInTheDocument()
  expect(screen.getByText(/since 1 Dec$/)).toBeInTheDocument()
})

test('shows the VAT that is not paid yet', async () => {
  const tax = { set_aside: 120050, vat: 24000, yours_to_use: 355950 }
  answer('get', '/api/v1/balances', { ...balances, tax })
  const { container } = renderApp(<Balances />)
  await screen.findByRole('heading', { name: 'Total balance' })

  expect(container).toHaveTextContent(
    /tax1,200.50\s€Set aside for VAT240\s€Yours to use3,559.50\s€/,
  )
})
