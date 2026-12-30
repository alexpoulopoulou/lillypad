import { fireEvent, render, screen } from '@testing-library/react'
import { useState } from 'react'
import { expect, test } from 'vitest'
import { Dialog } from './Dialog.tsx'

function Example() {
  const [open, setOpen] = useState(false)
  return (
    <>
      <button onClick={() => setOpen(true)}>Edit</button>
      {open && (
        <Dialog title="Edit note" onClose={() => setOpen(false)}>
          <button>Save</button>
        </Dialog>
      )}
    </>
  )
}

function open() {
  render(<Example />)
  const button = screen.getByRole('button', { name: 'Edit' })
  button.focus()
  fireEvent.click(button)
  return button
}

test('opens over the page', () => {
  open()

  expect(screen.getByRole('dialog', { name: 'Edit note' })).toHaveAttribute(
    'open',
  )
})

test('closes with its button, and returns the focus', () => {
  const button = open()

  fireEvent.click(screen.getByRole('button', { name: 'Close' }))

  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  expect(button).toHaveFocus()
})

test('closes with Escape, and returns the focus', () => {
  const button = open()

  // This is what a browser sends for Escape.
  fireEvent(
    screen.getByRole('dialog'),
    new Event('cancel', { cancelable: true }),
  )

  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  expect(button).toHaveFocus()
})
