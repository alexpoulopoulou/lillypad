import { type ReactNode, useRef } from 'react'
import {
  formatMonthAndYear,
  formatShortMonth,
  type Month,
} from '../format/dates.ts'
import type { Cents } from '../format/money.ts'
import styles from './MonthChart.module.css'
import { hasLabel, makeAmountScale, makeMonthScale } from './scales.ts'
import { useWidth } from './useWidth.ts'

const AXIS_HEIGHT = 24

/** Where things are in the chart, in pixels. */
export type Plot = {
  /** The width that each month has. */
  band: number
  /** The middle of a month. */
  x: (index: number) => number
  y: (cents: Cents) => number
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
  /** Draws the marks. */
  children: (plot: Plot) => ReactNode
}

/** The base of every chart with months: its size, its axis and its zero line. */
export function MonthChart({
  label,
  months,
  amounts,
  height,
  top = 8,
  children,
}: Props) {
  const container = useRef<HTMLDivElement>(null)
  const width = useWidth(container)
  const known = amounts.filter((amount) => amount !== null)
  const count = months.length
  const { band, center } = makeMonthScale(count, width)
  const y = makeAmountScale(known, { top, bottom: height - AXIS_HEIGHT })
  const isLong = count > 12
  const formatMonth = isLong ? formatMonthAndYear : formatShortMonth

  return (
    <div ref={container} className={styles.chart} style={{ height }}>
      {known.length === 0 ? (
        <p className={styles.empty} style={{ height }}>
          No data yet.
        </p>
      ) : (
        <svg role="img" aria-label={label} width={width} height={height}>
          <line className={styles.zero} x2={width} y1={y(0)} y2={y(0)} />
          {children({ band, x: center, y })}
          {months.map(
            (month, index) =>
              hasLabel(index, { count, band, room: isLong ? 48 : 28 }) && (
                <text
                  key={index}
                  className={styles.month}
                  x={center(index)}
                  y={height - 6}
                >
                  {formatMonth(month)}
                </text>
              ),
          )}
        </svg>
      )}
    </div>
  )
}
