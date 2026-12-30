import { fireEvent, screen, waitFor } from '@testing-library/react'
import { beforeEach, expect, test } from 'vitest'
import { settings } from '../../test/answers.ts'
import { answer, refuse } from '../../test/fakeApi.ts'
import { renderApp } from '../../test/renderApp.tsx'
import { Figures } from './Figures.tsx'

const URL = '/api/v1/settings'
const TAX = 'Income tax, in % of taxable income'
const MONTHS = 'Months that Runway looks back'
const DAY = 'Day on which a month starts'

beforeEach(async () => {
  answer('get', URL, settings)
  renderApp(<Figures />)
  await screen.findByLabelText(TAX)
})

const type = (label: string, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } })
const save = () => fireEvent.click(screen.getByRole('button', { name: 'Save' }))

test('saves every setting together', async () => {
  const requests = answer('put', URL, settings)
  expect(screen.getByLabelText(TAX)).toHaveValue('10')

  type(TAX, '22.5')
  type(MONTHS, '6')
  save()

  expect(await screen.findByText('Saved.')).toBeInTheDocument()
  expect(await requests[0].json()).toEqual({
    income_tax_rate_bp: 2250,
    tax_prepayment_rate_bp: 5000,
    runway_months: 6,
    month_start_day: 1,
  })
})

test('takes a start day from 1 to 28', async () => {
  const requests = answer('put', URL, settings)

  for (const day of ['0', '29', '1.5', '']) {
    type(DAY, day)
    save()
    expect(screen.getByLabelText(DAY)).toHaveAccessibleDescription(
      /from 1 to 28/,
    )
  }
  expect(requests).toHaveLength(0)

  for (const [index, day] of ['28', '1'].entries()) {
    type(DAY, day)
    save()
    await waitFor(() => expect(requests).toHaveLength(index + 1))
    expect(await requests[index].json()).toMatchObject({
      month_start_day: Number(day),
    })
    await screen.findByText('Saved.')
  }
})

test('warns when a change also counts for the past', () => {
  type(MONTHS, '6')
  expect(screen.queryByText(/figures of the past/)).not.toBeInTheDocument()

  type(DAY, '10')
  expect(screen.getByText(/figures of the past/)).toBeInTheDocument()
})

test('says when saving failed', async () => {
  refuse('put', URL, 422, 'It failed.')

  type(TAX, '5')
  save()

  expect(await screen.findByRole('alert')).toHaveTextContent('It failed.')
  expect(screen.getByLabelText(TAX)).toHaveValue('5')
})
