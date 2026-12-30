import { arc, pie, type PieArcDatum } from 'd3-shape'
import { useRef, useState } from 'react'
import { useOutsidePress } from '../components/useOutsidePress.ts'
import { type Cents, formatEuro, formatShare } from '../format/money.ts'
import styles from './DonutChart.module.css'
import type { Series } from './series.ts'
import { ValueBox } from './ValueBox.tsx'

const RADIUS = 100

type Slice<Id extends string> = Series<Id> & { amount: Cents }

type Props<Id extends string> = {
  slices: readonly Slice<Id>[]
}

/**
 * A ring that shows what a total is made of. Zero, or a refund that is larger
 * than what was spent, can't be a slice, but it still counts in the total.
 */
export function DonutChart<Id extends string>({ slices }: Props<Id>) {
  const container = useRef<HTMLDivElement>(null)
  const [active, setActive] = useState<Id | null>(null)
  useOutsidePress(container, active !== null, () => setActive(null))

  const drawn = slices.filter(({ amount }) => amount > 0)
  if (drawn.length === 0) {
    return <p className={styles.empty}>Nothing to show in this period.</p>
  }

  const total = slices.reduce((sum, { amount }) => sum + amount, 0)
  const whole = drawn.reduce((sum, { amount }) => sum + amount, 0)
  const drawSlice = arc<PieArcDatum<Slice<Id>>>()
    .innerRadius(RADIUS * 0.72)
    .outerRadius(RADIUS)
  // In the order of the legend, and not of the size.
  const arcs = pie<Slice<Id>>()
    .sort(null)
    .value(({ amount }) => amount)(drawn)
  const chosen = drawn.find(({ id }) => id === active)

  return (
    <div ref={container} className={styles.donut}>
      <svg viewBox={`${-RADIUS} ${-RADIUS} ${2 * RADIUS} ${2 * RADIUS}`}>
        {arcs.map((slice) => {
          const { id, label, color, amount } = slice.data
          const share = formatShare(amount / whole)
          return (
            <path
              key={id}
              role="img"
              aria-label={`${label}: ${share}, ${formatEuro(amount)}`}
              tabIndex={0}
              className={`${styles.slice} ${id === active ? styles.active : ''}`}
              fill={color}
              d={drawSlice(slice) ?? undefined}
              onPointerEnter={() => setActive(id)}
              onPointerDown={() => setActive(id)}
              onPointerLeave={({ pointerType }) => {
                // A finger leaves right after a tap, when the values should stay.
                if (pointerType !== 'touch') setActive(null)
              }}
              onFocus={() => setActive(id)}
              onBlur={() => setActive(null)}
              onKeyDown={({ key }) => {
                if (key === 'Escape') setActive(null)
              }}
            />
          )
        })}
      </svg>
      <p className={styles.center}>
        Total <strong>{formatEuro(total)}</strong>
      </p>
      {chosen && (
        <ValueBox
          title={chosen.label}
          rows={[
            {
              value: formatShare(chosen.amount / whole),
              name: formatEuro(chosen.amount),
              color: chosen.color,
            },
          ]}
          place={0.5}
        />
      )}
    </div>
  )
}
