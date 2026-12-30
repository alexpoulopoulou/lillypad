import { expect, test } from 'vitest'
import {
  hasLabel,
  keepInside,
  makeAmountScale,
  makeMonthScale,
} from './scales.ts'

const range = { top: 0, bottom: 100 }

test.each([
  { name: 'positive', amounts: [50, 200], zero: 100, highest: 0 },
  { name: 'mixed', amounts: [-100, 100], zero: 50, highest: 0 },
  { name: 'only negative', amounts: [-200, -50], zero: 0, highest: 25 },
  { name: 'only zeros', amounts: [0, 0], zero: 100, highest: 100 },
])('fits $name amounts, and zero', ({ amounts, zero, highest }) => {
  const y = makeAmountScale(amounts, range)

  expect(y(0)).toBe(zero)
  expect(y(Math.max(...amounts))).toBe(highest)
})

test('gives each month the same width', () => {
  const { band, center } = makeMonthScale(4, 200)

  expect(band).toBe(50)
  expect([0, 1, 2, 3].map(center)).toEqual([25, 75, 125, 175])
})

test('leaves out labels when there is no room, but never the last', () => {
  const labelled = (band: number) =>
    [0, 1, 2, 3, 4, 5].filter((index) =>
      hasLabel(index, { count: 6, band, room: 30 }),
    )

  expect(labelled(30)).toEqual([0, 1, 2, 3, 4, 5])
  expect(labelled(20)).toEqual([1, 3, 5])
})

test('moves a label at the edge inside the chart', () => {
  expect([5, 100, 195].map((x) => keepInside(x, 40, 200))).toEqual([
    20, 100, 180,
  ])
})
