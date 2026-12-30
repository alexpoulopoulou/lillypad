import { fireEvent, render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { TooltipIcon } from './TooltipIcon.tsx'

function open() {
  render(
    <TooltipIcon kind="danger" messages={['Sync failed.', 'Link again.']} />,
  )
  return screen.getByRole('button', { name: 'Problem' })
}
const tooltip = () => screen.queryByRole('tooltip')

test('opens on hover', () => {
  const icon = open()
  expect(tooltip()).not.toBeInTheDocument()

  fireEvent.mouseEnter(icon.parentElement!)
  expect(tooltip()).toHaveTextContent('Sync failed.Link again.')

  fireEvent.mouseLeave(icon.parentElement!)
  expect(tooltip()).not.toBeInTheDocument()
})

test('opens with a tap, and closes with a tap elsewhere', () => {
  const icon = open()

  fireEvent.click(icon)
  fireEvent.pointerDown(tooltip()!)
  expect(tooltip()).toBeInTheDocument()

  fireEvent.pointerDown(document.body)
  expect(tooltip()).not.toBeInTheDocument()
})

test('opens with the keyboard focus, and closes with Escape', () => {
  const icon = open()

  fireEvent.focus(icon)
  expect(tooltip()).toBeInTheDocument()

  fireEvent.keyDown(icon, { key: 'Escape' })
  expect(tooltip()).not.toBeInTheDocument()
})

test('screen readers get the messages without opening it', () => {
  expect(open()).toHaveAccessibleDescription('Sync failed. Link again.')
})
