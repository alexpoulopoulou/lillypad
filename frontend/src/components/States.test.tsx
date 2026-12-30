import { fireEvent, render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { Empty, LoadError, Loading } from './States.tsx'

test('says that it is loading', () => {
  render(<Loading />)

  expect(screen.getByRole('status')).toHaveTextContent('Loading…')
})

test('shows an error, and tries again', () => {
  const retry = vi.fn()
  const error = new Error('No connection.')
  const { rerender } = render(<LoadError error={error} onRetry={retry} />)
  expect(screen.getByRole('alert')).toHaveTextContent('No connection.')
  const button = screen.getByRole('button', { name: 'Try again' })

  fireEvent.click(button)
  rerender(<LoadError error={error} onRetry={retry} retrying />)
  fireEvent.click(button)

  expect(retry).toHaveBeenCalledOnce()
})

test('shows a message with an action when there is nothing', () => {
  render(
    <Empty message="No rules yet.">
      <button>Add a rule</button>
    </Empty>,
  )

  expect(screen.getByText('No rules yet.')).toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Add a rule' })).toBeInTheDocument()
})
