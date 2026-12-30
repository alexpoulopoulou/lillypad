import {
  type KeyboardEvent,
  type PointerEvent,
  type ReactNode,
  useRef,
  useState,
} from 'react'
import { useOutsidePress } from '../components/useOutsidePress.ts'
import {
  formatLongMonth,
  formatMonthAndYear,
  formatShortMonth,
  type Month,
} from '../format/dates.ts'
import type { Cents } from '../format/money.ts'
import styles from './MonthChart.module.css'
import {
  hasLabel,
  keepInside,
  makeAmountScale,
  makeMonthScale,
} from './scales.ts'
import { useWidth } from './useWidth.ts'
import { ValueBox, type ValueRow } from './ValueBox.tsx'

const AXIS_HEIGHT = 24

/** Where things are in the chart, in pixels. */
export type Plot = {
  /** The width that each month has. */
  band: number
  /** The middle of a month. */
  x: (index: number) => number
  y: ReturnType<typeof makeAmountScale>
}

type Props = {
  /** Says what the chart shows, for screen readers. */
  label: string
  months: readonly Month[]
  /** Every amount that has to fit. `null` stands for no data. */
  amounts: readonly (Cents | null)[]
  height: number
  /** Room above the highest amount, such as for its label. */
  top?: number
  /** How the chart shows the month that somebody points at. */
  pointer?: 'band' | 'line'
  /** The values of a month. Without any, the month has no data. */
  rowsOf: (index: number) => ValueRow[]
  /** Draws the marks. */
  children: (plot: Plot) => ReactNode
}

/**
 * The base of every chart with months: its size, its axis and its zero line.
 *
 * Pointing at a month, tapping it or moving to it with the arrow keys shows its
 * values.
 */
export function MonthChart({
  label,
  months,
  amounts,
  height,
  top = 8,
  pointer = 'band',
  rowsOf,
  children,
}: Props) {
  const container = useRef<HTMLDivElement>(null)
  const width = useWidth(container)
  const known = amounts.filter((amount) => amount !== null)
  const count = months.length
  const { band, center } = makeMonthScale(count, width)
  const y = makeAmountScale(known, { top, bottom: height - AXIS_HEIGHT })
  const isLong = count > 12
  // The width of a label, and with the space to the next one.
  const labelWidth = isLong ? 40 : 24
  const room = isLong ? 56 : 28
  const formatMonth = isLong ? formatMonthAndYear : formatShortMonth

  // The month whose values are on the screen.
  const [active, setActive] = useState<number | null>(null)
  useOutsidePress(container, active !== null, () => setActive(null))
  const last = count - 1

  const point = ({ clientX, currentTarget }: PointerEvent) => {
    const x = clientX - currentTarget.getBoundingClientRect().left
    setActive(Math.min(last, Math.max(0, Math.floor(x / band))))
  }

  const move = (event: KeyboardEvent) => {
    const from = active ?? last
    const targets = new Map([
      ['ArrowLeft', Math.max(0, from - 1)],
      ['ArrowRight', Math.min(last, from + 1)],
      ['Home', 0],
      ['End', last],
      ['Escape', null],
    ])
    const target = targets.get(event.key)
    if (target === undefined) return
    // The arrow keys would also scroll the page.
    event.preventDefault()
    setActive(target)
  }

  if (known.length === 0) {
    return (
      <p className={styles.empty} style={{ height }}>
        No data yet.
      </p>
    )
  }

  return (
    <div
      ref={container}
      role="group"
      aria-label={label}
      tabIndex={0}
      className={styles.chart}
      style={{ height }}
      onPointerDown={point}
      onPointerMove={point}
      onPointerLeave={({ pointerType }) => {
        // A finger leaves right after a tap, when the values should stay.
        if (pointerType !== 'touch') setActive(null)
      }}
      onFocus={() => setActive((index) => index ?? last)}
      onBlur={() => setActive(null)}
      onKeyDown={move}
    >
      <svg aria-hidden width={width} height={height}>
        {active !== null && (
          <rect
            className={styles[pointer]}
            x={center(active) - (pointer === 'line' ? 0.5 : band / 2)}
            width={pointer === 'line' ? 1 : band}
            height={height - AXIS_HEIGHT}
          />
        )}
        <line className={styles.zero} x2={width} y1={y(0)} y2={y(0)} />
        {children({ band, x: center, y })}
        {months.map(
          (month, index) =>
            hasLabel(index, { count, band, room }) && (
              <text
                key={index}
                className={styles.month}
                x={keepInside(center(index), labelWidth, width)}
                y={height - 6}
              >
                {formatMonth(month)}
              </text>
            ),
        )}
      </svg>
      {/* Screen readers read the values out when the month changes. */}
      <div aria-live="polite">
        {active !== null && months[active] && (
          <ValueBox
            title={formatLongMonth(months[active])}
            rows={rowsOf(active)}
            place={center(active) / width}
          />
        )}
      </div>
    </div>
  )
}
