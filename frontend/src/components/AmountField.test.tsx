import { fireEvent, render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { AmountField } from './AmountField.tsx'

function type(text: string) {
  const change = vi.fn()
  render(<AmountField label="Amount" initial={527050} onChange={change} />)
  const field = screen.getByLabelText('Amount')
  expect(field).toHaveValue('5.270,50')
  fireEvent.change(field, { target: { value: text } })
  return { field, change }
}

test('returns cents', () => {
  const { field, change } = type('12,50')
  fireEvent.blur(field)

  expect(change).toHaveBeenLastCalledWith(1250)
  expect(field).toBeValid()
})

test.each(['12.50', '-5'])('explains what is wrong with %s', (text) => {
  const { field, change } = type(text)
  expect(change).toHaveBeenLastCalledWith(null)
  expect(field).toBeValid()

  fireEvent.blur(field)

  expect(field).toHaveAccessibleDescription('Type an amount such as 12,50.')
})

test('an empty field shows the error of the form', () => {
  render(<AmountField label="Amount" onChange={vi.fn()} error="Required" />)
  const field = screen.getByLabelText('Amount')

  fireEvent.blur(field)

  expect(field).toHaveAccessibleDescription('Required')
})
