import { area, line } from 'd3-shape'
import type { Month } from '../format/dates.ts'
import { type Cents, formatEuro } from '../format/money.ts'
import styles from './AreaChart.module.css'
import { ChartTable } from './ChartTable.tsx'
import { MonthChart } from './MonthChart.tsx'

type Props = {
  /** Says what the chart shows, for screen readers. */
  label: string
  /** `null` stands for no data, and leaves a gap in the line. */
  data: readonly { month: Month; total: Cents | null }[]
}

/** A line with a light fill, and the amount of the last month above it. */
export function AreaChart({ label, data }: Props) {
  const lastIndex = data.findLastIndex(({ total }) => total !== null)
  const last = data[lastIndex]?.total ?? 0

  return (
    <figure>
      <MonthChart
        label={label}
        months={data.map(({ month }) => month)}
        amounts={data.map(({ total }) => total)}
        height={216}
        top={30}
        pointer="line"
        rowsOf={(index) => {
          const { total } = data[index]
          return total === null
            ? []
            : [{ value: formatEuro(total), name: 'Total' }]
        }}
      >
        {({ x, y }) => {
          const points = data.map(({ total }, index) => ({
            x: x(index),
            y: total === null ? null : y(total),
          }))
          type Point = (typeof points)[number]
          const hasData = (point: Point) => point.y !== null
          const getY = (point: Point) => point.y ?? 0
          const drawArea = area<Point>(({ x }) => x, y(0), getY)
          const drawLine = line<Point>(({ x }) => x, getY)
          // Near the left edge, the amount has no room before the mark.
          const isLeft = lastIndex < data.length / 2 - 1
          return (
            <>
              <path
                className={styles.area}
                d={drawArea.defined(hasData)(points) ?? undefined}
              />
              <path
                className={styles.line}
                d={drawLine.defined(hasData)(points) ?? undefined}
              />
              <circle
                className={styles.last}
                cx={x(lastIndex)}
                cy={y(last)}
                r={5}
              />
              <text
                className={styles.amount}
                x={x(lastIndex) + (isLeft ? -5 : 5)}
                y={y(last) - 12}
                textAnchor={isLeft ? 'start' : 'end'}
              >
                {formatEuro(last)}
              </text>
            </>
          )
        }}
      </MonthChart>
      <ChartTable data={data} series={[{ id: 'total', label: 'Total' }]} />
    </figure>
  )
}
