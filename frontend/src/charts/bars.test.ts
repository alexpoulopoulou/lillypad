import { expect, test } from 'vitest'
import { drawBar } from './bars.ts'

test('rounds the end away from zero', () => {
  const bar = { x: 10, width: 20, from: 100 }

  expect(drawBar({ ...bar, to: 50 })).toBe(
    'M0,100V54Q0,50 4,50H16Q20,50 20,54V100Z',
  )
  // Below zero.
  expect(drawBar({ ...bar, to: 150 })).toBe(
    'M0,100V146Q0,150 4,150H16Q20,150 20,146V100Z',
  )
})
