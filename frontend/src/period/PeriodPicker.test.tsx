import { fireEvent, screen } from '@testing-library/react'
import { useLocation } from 'react-router'
import { expect, test } from 'vitest'
import { renderApp } from '../test/renderApp.tsx'
import { PeriodPicker } from './PeriodPicker.tsx'
import { usePeriod } from './usePeriod.ts'

// Stands for the answers of the backend.
const days = {
  this_month: { first_day: '2026-03-10', last_day: '2026-04-09' },
  last_month: { first_day: '2026-02-10', last_day: '2026-03-09' },
  year_to_date: { first_day: '2026-01-10', last_day: '2026-03-20' },
}

function Example() {
  const [period] = usePeriod()
  const { search } = useLocation()
  return (
    <>
      <PeriodPicker
        days={
          'period' in period
            ? days[period.period]
            : { first_day: period.from, last_day: period.to }
        }
      />
      <output>{search}</output>
    </>
  )
}

const click = (name: string) =>
  fireEvent.click(screen.getByRole('button', { name }))
const address = () => screen.getByRole('status').textContent
const chosen = () => screen.queryByRole('button', { pressed: true })

test('starts with this month', () => {
  renderApp(<Example />)

  expect(chosen()).toHaveTextContent('This month')
  expect(screen.getByText(/^10 Mar\s–\s9 Apr 2026$/)).toBeInTheDocument()
})

test('a preset changes the address and the days', () => {
  renderApp(<Example />)

  click('Last month')

  expect(address()).toBe('?period=last_month')
  expect(chosen()).toHaveTextContent('Last month')
  expect(screen.getByText(/^10 Feb\s–\s9 Mar 2026$/)).toBeInTheDocument()
})

const type = (label: string, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } })

test('a custom period starts with the days on the screen', () => {
  renderApp(<Example />)
  click('Custom')
  expect(screen.getByLabelText('First day')).toHaveValue('2026-03-10')

  type('First day', '2025-12-01')
  type('Last day', '2026-01-31')
  click('Show')

  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  expect(address()).toBe('?from=2025-12-01&to=2026-01-31')
  expect(chosen()).toHaveTextContent('Custom')
  expect(screen.getByText(/^1 Dec 2025\s–\s31 Jan 2026$/)).toBeInTheDocument()
})

test('refuses a last day before the first one', () => {
  renderApp(<Example />)
  click('Custom')

  type('Last day', '2026-03-09')
  click('Show')

  expect(screen.getByLabelText('Last day')).toHaveAccessibleDescription(
    'The last day is before the first one.',
  )
  expect(address()).toBe('')
})
