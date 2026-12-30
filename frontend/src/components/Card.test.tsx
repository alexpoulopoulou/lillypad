import { render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { Card } from './Card.tsx'

test('its title is a heading', () => {
  render(<Card title="Runway">6 months</Card>)

  expect(
    screen.getByRole('heading', { level: 2, name: 'Runway' }),
  ).toBeInTheDocument()
  expect(screen.getByText('6 months')).toBeInTheDocument()
})

test('has no heading without a title', () => {
  render(<Card>6 months</Card>)

  expect(screen.queryByRole('heading')).not.toBeInTheDocument()
})
