import { render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { insights } from '../../test/answers.ts'
import { ChangesCard } from './ChangesCard.tsx'
import styles from './ChangesCard.module.css'

const { changes } = insights

const help = () => screen.getByRole('tooltip', { hidden: true })

test('lists what changed in a running month', () => {
  const { container } = render(<ChangesCard changes={changes} />)

  expect(
    screen.getByRole('heading', { name: 'What changed, December 2026' }),
  ).toBeInTheDocument()
  const [travel, books] = screen.getAllByRole('listitem')
  expect(travel).toHaveTextContent(/^Travel100\s€, usually 300\s€-200\s€$/)
  expect(books).toHaveTextContent(/^Books150\s€, usually 50\s€\+100\s€$/)
  // Less to the left, and half as much more to the right.
  expect(container.querySelector(`.${styles.less}`)).toHaveStyle('width: 50%')
  expect(container.querySelector(`.${styles.more}`)).toHaveStyle('width: 25%')
  expect(help()).toHaveTextContent(
    'compared with the same days in the 2 full months before, on average.',
  )
  expect(help()).toHaveTextContent('Fixed bills')
})

test('compares a full month with whole months', () => {
  render(
    <ChangesCard changes={{ ...changes, is_running: false, month_count: 1 }} />,
  )

  expect(help()).toHaveTextContent(
    /^The month is compared with the full month before.$/,
  )
})

test('says when nothing changed', () => {
  render(<ChangesCard changes={{ ...changes, categories: [] }} />)

  expect(
    screen.getByText('Nothing differs from your usual month.'),
  ).toBeInTheDocument()
})

test('says when there is nothing to compare with', () => {
  render(
    <ChangesCard changes={{ ...changes, categories: [], month_count: 0 }} />,
  )

  expect(
    screen.getByText('Needs at least one full month to compare with.'),
  ).toBeInTheDocument()
  expect(screen.queryByRole('tooltip', { hidden: true })).toBeNull()
})
