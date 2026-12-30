import { useState } from 'react'
import { type Cents, formatEuro, parseAmount } from '../format/money.ts'
import { TextField } from './Fields.tsx'

type Props = {
  label: string
  /** The amount to start with. */
  initial?: Cents
  /** Gets `null` for as long as the text isn't clearly an amount. */
  onChange: (cents: Cents | null) => void
  error?: string
  required?: boolean
}

/** A field for an amount in euros. It has no sign, so ask for the direction. */
export function AmountField({ initial, onChange, error, ...rest }: Props) {
  const [text, setText] = useState(
    initial === undefined ? '' : formatEuro(initial, { symbol: false }),
  )
  // While somebody is typing, half an amount isn't a mistake yet.
  const [left, setLeft] = useState(false)
  const isUnclear = left && text.trim() !== '' && parseAmount(text) === null

  return (
    <TextField
      {...rest}
      value={text}
      // No `inputMode`: a phone set to Greek has only a comma on its number keys.
      autoComplete="off"
      error={isUnclear ? 'Type an amount such as 12.50.' : error}
      onBlur={() => setLeft(true)}
      onChange={(next) => {
        setText(next)
        setLeft(false)
        onChange(parseAmount(next))
      }}
    />
  )
}
