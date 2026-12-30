import { fireEvent, render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { CheckboxField, DateField, SelectField, TextField } from './Fields.tsx'

const options = [
  { value: '', label: 'None' },
  { value: 'one', label: 'One' },
]

test('a text field', () => {
  const change = vi.fn()
  render(<TextField label="Note" value="" onChange={change} error="Too long" />)
  const field = screen.getByLabelText('Note')

  fireEvent.change(field, { target: { value: 'Mine' } })

  expect(change).toHaveBeenCalledWith('Mine')
  expect(field).toBeInvalid()
  expect(field).toHaveAccessibleDescription('Too long')
})

test('a date field', () => {
  const change = vi.fn()
  render(<DateField label="From" value="" onChange={change} />)
  const field = screen.getByLabelText('From')

  fireEvent.change(field, { target: { value: '2026-12-10' } })

  expect(change).toHaveBeenCalledWith('2026-12-10')
  expect(field).toBeValid()
  expect(field).not.toHaveAccessibleDescription()
})

test('a select', () => {
  const change = vi.fn()
  render(
    <SelectField
      label="Category"
      value=""
      options={options}
      onChange={change}
      error="Choose one"
    />,
  )
  const field = screen.getByLabelText('Category')

  fireEvent.change(field, { target: { value: 'one' } })

  expect(change).toHaveBeenCalledWith('one')
  expect(field).toHaveAccessibleDescription('Choose one')
})

test('a checkbox', () => {
  const change = vi.fn()
  render(
    <CheckboxField
      label="Transfer"
      value={false}
      onChange={change}
      error="Not possible"
    />,
  )
  const field = screen.getByLabelText('Transfer')

  fireEvent.click(field)

  expect(change).toHaveBeenCalledWith(true)
  expect(field).toHaveAccessibleDescription('Not possible')
})
