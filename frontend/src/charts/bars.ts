const LARGEST_RADIUS = 4

type Bar = {
  /** The middle of the bar. */
  x: number
  width: number
  /** The end near zero, and the end away from it. */
  from: number
  to: number
}

/** The outline of a bar. Only the corners away from zero are round. */
export function drawBar({ x, width, from, to }: Bar): string {
  const left = x - width / 2
  const right = x + width / 2
  const radius = Math.min(LARGEST_RADIUS, width / 2, Math.abs(to - from))
  // Towards zero: down for a bar above it, and up for one below it.
  const back = to < from ? radius : -radius
  return [
    `M${left},${from}V${to + back}`,
    `Q${left},${to} ${left + radius},${to}`,
    `H${right - radius}`,
    `Q${right},${to} ${right},${to + back}`,
    `V${from}Z`,
  ].join('')
}
