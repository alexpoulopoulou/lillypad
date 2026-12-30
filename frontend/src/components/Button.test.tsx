import { fireEvent, render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { Button } from './Button.tsx'

test('runs its action', () => {
  const save = vi.fn()
  render(<Button onClick={save}>Save</Button>)

  fireEvent.click(screen.getByRole('button', { name: 'Save' }))

  expect(save).toHaveBeenCalledOnce()
})

test('does nothing while it is busy, but keeps the focus', () => {
  const save = vi.fn()
  const { rerender } = render(<Button onClick={save}>Save</Button>)
  const button = screen.getByRole('button', { name: 'Save' })
  button.focus()

  rerender(
    <Button busy onClick={save}>
      Save
    </Button>,
  )
  fireEvent.click(button)

  expect(save).not.toHaveBeenCalled()
  expect(button).toHaveAttribute('aria-busy', 'true')
  expect(button).toHaveFocus()
})

test('sends its form once', () => {
  const send = vi.fn((event: { preventDefault: () => void }) =>
    event.preventDefault(),
  )
  const form = (busy: boolean) => (
    <form onSubmit={send}>
      <Button type="submit" busy={busy}>
        Save
      </Button>
    </form>
  )
  const { rerender } = render(form(false))
  fireEvent.click(screen.getByRole('button'))
  rerender(form(true))
  fireEvent.click(screen.getByRole('button'))

  expect(send).toHaveBeenCalledOnce()
})
