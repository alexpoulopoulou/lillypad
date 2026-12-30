import { scaleBand, scaleLinear } from 'd3-scale'
import type { Cents } from '../format/money.ts'

/** Turns an amount into a height. Zero is always inside the chart. */
export function makeAmountScale(
  amounts: readonly Cents[],
  { top, bottom }: { top: number; bottom: number },
) {
  const lowest = Math.min(0, ...amounts)
  const highest = Math.max(0, ...amounts)
  // With only zeros, the line at zero is at the bottom.
  const domain = lowest === highest ? [0, 1] : [lowest, highest]
  return scaleLinear(domain, [bottom, top])
}

/** Gives each month a band of the same width. */
export function makeMonthScale(count: number, width: number) {
  const scale = scaleBand([...Array(count).keys()], [0, width])
  const band = scale.bandwidth()
  return { band, center: (index: number) => (scale(index) ?? 0) + band / 2 }
}

/** Moves the middle of a label, so that none of it is outside the chart. */
export function keepInside(center: number, room: number, width: number) {
  return Math.max(room / 2, Math.min(width - room / 2, center))
}

/**
 * Tells which months get a label when there is no room for all of them. The last
 * one always does, because it is the one that people look for.
 */
export function hasLabel(
  index: number,
  { count, band, room }: { count: number; band: number; room: number },
): boolean {
  const step = Math.max(1, Math.ceil(room / band))
  return (count - 1 - index) % step === 0
}
