import { fireEvent, render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import App from './App.tsx'

test('counts button clicks', () => {
  render(<App />)

  fireEvent.click(screen.getByRole('button', { name: 'Count is 0' }))

  expect(screen.getByRole('button', { name: 'Count is 1' })).toBeInTheDocument()
})
