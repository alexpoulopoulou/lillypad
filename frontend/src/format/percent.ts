/** Parts of a percentage, as a whole number: 1% is 100. */
export type BasisPoints = number

/** `22.5`, without the sign, for a field. */
export function formatPercent(points: BasisPoints): string {
  return String(points / 100)
}

/** Reads a percentage from 0 to 100. Returns `null` if it isn't clearly one. */
export function parsePercent(text: string): BasisPoints | null {
  const match = /^(\d{1,3})(?:\.(\d{1,2}))?$/.exec(text.replace(/\s|%/g, ''))
  if (!match) return null
  const [, whole, decimals = ''] = match
  // Joined as text, so no fraction is ever calculated.
  const points = Number(whole + decimals.padEnd(2, '0'))
  return points <= 10_000 ? points : null
}
