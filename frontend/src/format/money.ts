/** An amount in integer euro cents, as the API gives it. */
export type Cents = number

type EuroOptions = {
  /** Also show `,00`. Otherwise cents only appear when there are any. */
  alwaysShowCents?: boolean
  /** Leave the symbol out where a heading already says "in €". */
  symbol?: boolean
}

/**
 * Formats an amount the Greek way: `5.270 €` or `5.270,50 €`.
 *
 * It only uses whole numbers, so an amount never becomes a fraction of a euro.
 */
export function formatEuro(
  cents: Cents,
  { alwaysShowCents = false, symbol = true }: EuroOptions = {},
): string {
  if (!Number.isSafeInteger(cents)) {
    throw new RangeError('An amount must be a whole number of cents.')
  }
  const absolute = Math.abs(cents)
  const rest = absolute % 100
  const euros = groupThousands((absolute - rest) / 100)
  const decimals =
    alwaysShowCents || rest > 0 ? `,${String(rest).padStart(2, '0')}` : ''
  // The space doesn't break, so the symbol stays on the line of the number.
  return `${cents < 0 ? '-' : ''}${euros}${decimals}${symbol ? '\u00a0€' : ''}`
}

// The backend refuses more than a billion euros.
const LARGEST: Cents = 100_000_000_000

/**
 * Reads an amount that a person typed: `12`, `12.5`, `1,234.50` or `12 €`.
 *
 * Typing has a dot for cents and a comma for thousands, the other way around than
 * `formatEuro`. Returns `null` for text that isn't clearly an amount, such as
 * `12,50`.
 */
export function parseAmount(text: string): Cents | null {
  const match = /^(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d{1,2}))?$/.exec(
    text.replace(/\s|€/g, ''),
  )
  if (!match) return null
  const [, euros, decimals = ''] = match
  // Joined as text, so no fraction of a euro is ever calculated.
  const cents = Number(euros.replaceAll(',', '') + decimals.padEnd(2, '0'))
  return cents <= LARGEST ? cents : null
}

/** Writes an amount the way `parseAmount` reads it: `5,270.50`. */
export function formatForTyping(cents: Cents): string {
  const text = formatEuro(cents, { symbol: false })
  return text.replace(/[.,]/g, (sign) => (sign === '.' ? ',' : '.'))
}

/** A short, rounded amount for the labels of a chart: `850`, `5,1k` or `12k`. */
export function formatCompact(cents: Cents): string {
  const absolute = Math.abs(cents)
  const text = compact(absolute)
  return cents < 0 && text !== '0' ? `-${text}` : text
}

function compact(cents: Cents): string {
  const euros = Math.round(cents / 100)
  if (euros < 1000) return String(euros)
  const tenths = Math.round(cents / 10_000)
  if (tenths >= 100) return `${groupThousands(Math.round(cents / 100_000))}k`
  const decimal = tenths % 10
  return `${(tenths - decimal) / 10}${decimal > 0 ? `,${decimal}` : ''}k`
}

function groupThousands(value: number): string {
  return String(value).replace(/\B(?=(\d{3})+$)/g, '.')
}

/** A share, where 1 is all of it, as a whole percentage: `46%`. */
export function formatShare(share: number): string {
  if (share > 0 && share < 0.01) return '<1%'
  return `${Math.round(share * 100)}%`
}
