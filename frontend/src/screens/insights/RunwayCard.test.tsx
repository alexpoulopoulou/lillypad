import { render } from '@testing-library/react'
import { expect, test } from 'vitest'
import { insights } from '../../test/answers.ts'
import { RunwayCard } from './RunwayCard.tsx'

const { runway } = insights

test('shows the months, and what they are based on', () => {
  const { container } = render(<RunwayCard runway={runway} />)

  expect(container).toHaveTextContent('Runway5.5 months')
  expect(container).toHaveTextContent(
    /Total balance5,460\s€Average expenses1,000\s€Based onthe last 2 full months/,
  )
})

test('names a single month', () => {
  const { container } = render(
    <RunwayCard runway={{ ...runway, months: 1.02, month_count: 1 }} />,
  )

  expect(container).toHaveTextContent(/1 month(?!s)/)
  expect(container).toHaveTextContent('Based onthe last full month')
})

test.each([
  [{ total_balance: null }, 'No balance is known yet.'],
  [
    { month_count: 0, average_expenses: null },
    'Needs at least one full month of data.',
  ],
  [{ average_expenses: 0 }, 'There were no expenses in the last full months.'],
])('explains why it is not known: %o', (missing, reason) => {
  const { container } = render(
    <RunwayCard runway={{ ...runway, months: null, ...missing }} />,
  )

  expect(container).toHaveTextContent(`Runway–${reason}`)
})
