import { fireEvent, render, screen } from '@testing-library/react'
import { useState } from 'react'
import { expect, test } from 'vitest'
import { ChoiceButtons, ToggleButtons } from './FilterButtons.tsx'

const options = [
  { id: 'fixed', label: 'Fixed', color: 'black' },
  { id: 'variable', label: 'Variable', color: 'orange' },
] as const
type Id = (typeof options)[number]['id']

function Choice() {
  const [value, setValue] = useState<Id | null>(null)
  return (
    <ChoiceButtons
      label="Type"
      options={options}
      value={value}
      onChange={setValue}
    />
  )
}

function Toggles() {
  const [value, setValue] = useState<Id[]>(['fixed'])
  return (
    <ToggleButtons
      label="Types"
      options={options}
      value={value}
      onChange={setValue}
    />
  )
}

const pressed = () =>
  screen
    .getAllByRole('button')
    .filter((button) => button.getAttribute('aria-pressed') === 'true')
    .map((button) => button.textContent)

const click = (name: string) =>
  fireEvent.click(screen.getByRole('button', { name }))

test('one choice replaces the other', () => {
  render(<Choice />)
  expect(screen.getByRole('group', { name: 'Type' })).toBeInTheDocument()
  expect(pressed()).toEqual([])

  click('Fixed')
  click('Variable')

  expect(pressed()).toEqual(['Variable'])
})

test('each toggle is on or off', () => {
  render(<Toggles />)
  expect(screen.getByRole('group', { name: 'Types' })).toBeInTheDocument()

  click('Variable')
  expect(pressed()).toEqual(['Fixed', 'Variable'])

  click('Fixed')
  click('Variable')
  expect(pressed()).toEqual([])
})
