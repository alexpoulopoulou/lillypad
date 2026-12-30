import { line } from 'd3-shape'
import { formatEuro } from '../format/money.ts'
import { drawBar } from './bars.ts'
import styles from './CashFlowChart.module.css'
import { ChartTable } from './ChartTable.tsx'
import { Legend } from './Legend.tsx'
import { MonthChart } from './MonthChart.tsx'
import type { MonthAmounts } from './series.ts'

const GAP = 2

const bars = [
  { id: 'income', label: 'Income', color: 'var(--color-accent)' },
  { id: 'expenses', label: 'Expenses', color: 'var(--chart-expenses)' },
] as const
const net = {
  id: 'net',
  label: 'Difference',
  color: 'var(--chart-net)',
} as const
const series = [...bars, net]

type CashFlowMonth = MonthAmounts<'income' | 'expenses' | 'net'>

type Props = {
  /** Says what the chart shows, for screen readers. */
  label: string
  data: readonly CashFlowMonth[]
}

/** Income next to expenses for each month, and a line for the difference. */
export function CashFlowChart({ label, data }: Props) {
  return (
    <figure>
      <Legend
        items={[
          ...bars.map((bar) => ({ ...bar, look: 'bar' as const })),
          { ...net, look: 'line' },
        ]}
      />
      <div className={styles.chart}>
        <MonthChart
          label={label}
          months={data.map(({ month }) => month)}
          amounts={data.flatMap((point) => series.map(({ id }) => point[id]))}
          height={264}
          rowsOf={(index) =>
            series.flatMap(({ id, label, color }) => {
              const amount = data[index][id]
              return amount === null
                ? []
                : [{ value: formatEuro(amount), name: label, color }]
            })
          }
        >
          {({ band, x, y }) => {
            const width = Math.min(24, (band * 0.75 - GAP) / 2)
            const drawLine = line<CashFlowMonth>(
              (_, index) => x(index),
              (point) => y(point.net ?? 0),
            ).defined((point) => point.net !== null)
            return (
              <>
                {y
                  .ticks(4)
                  .map(
                    (amount) =>
                      amount !== 0 && (
                        <line
                          key={amount}
                          className={styles.grid}
                          x2="100%"
                          y1={y(amount)}
                          y2={y(amount)}
                        />
                      ),
                  )}
                {data.map((point, index) =>
                  bars.map(({ id, color }, side) => {
                    const amount = point[id]
                    if (!amount) return null
                    const shift = (width + GAP) / 2
                    return (
                      <path
                        key={`${index}-${id}`}
                        fill={color}
                        d={drawBar({
                          x: x(index) + (side === 0 ? -shift : shift),
                          width,
                          from: y(0),
                          to: y(amount),
                        })}
                      />
                    )
                  }),
                )}
                <path className={styles.line} d={drawLine(data) ?? undefined} />
                {data.map(
                  (point, index) =>
                    point.net !== null && (
                      <circle
                        key={index}
                        className={styles.point}
                        cx={x(index)}
                        cy={y(point.net)}
                        r={4}
                      />
                    ),
                )}
              </>
            )
          }}
        </MonthChart>
      </div>
      <ChartTable data={data} series={series} />
    </figure>
  )
}
