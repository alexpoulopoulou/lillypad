import { stack, stackOffsetDiverging } from 'd3-shape'
import { useState } from 'react'
import { ToggleButtons } from '../components/FilterButtons.tsx'
import { formatCompact, formatEuro } from '../format/money.ts'
import { drawBar } from './bars.ts'
import { ChartTable } from './ChartTable.tsx'
import { MonthChart } from './MonthChart.tsx'
import type { MonthAmounts, Series } from './series.ts'
import styles from './StackedBarChart.module.css'

type Props<Id extends string> = {
  /** Says what the chart shows, for screen readers. */
  label: string
  data: readonly MonthAmounts<Id>[]
  series: readonly Series<Id>[]
  /** The parts that are on at first. Without it, all of them are. */
  initial?: readonly Id[]
}

/**
 * One bar for each month, with a part for each kind and the total above it. The
 * legend switches the parts on and off, and the total counts what is on.
 */
export function StackedBarChart<Id extends string>({
  label,
  data,
  series,
  initial = series.map(({ id }) => id),
}: Props<Id>) {
  const [on, setOn] = useState(initial)
  const shown = series.filter(({ id }) => on.includes(id))
  // Positive parts pile up from zero, and negative ones hang below it.
  const layers = stack<MonthAmounts<Id>, Id>()
    .keys(shown.map(({ id }) => id))
    .value((point, id) => point[id] ?? 0)
    .offset(stackOffsetDiverging)(data)
  const bars = data.map((point, index) => {
    const parts = shown.map(({ id, color }, layer) => {
      const [low, high] = layers[layer][index]
      return { id, color, low, high }
    })
    return {
      parts,
      hasData: shown.some(({ id }) => point[id] !== null),
      total: shown.reduce((sum, { id }) => sum + (point[id] ?? 0), 0),
      top: Math.max(0, ...parts.map(({ high }) => high)),
      bottom: Math.min(0, ...parts.map(({ low }) => low)),
    }
  })

  return (
    <figure>
      <div className={styles.legend}>
        <ToggleButtons
          label={`${label}: what to show`}
          options={series}
          value={on}
          onChange={setOn}
        />
      </div>
      {shown.length === 0 ? (
        <p className={styles.empty}>Choose at least one.</p>
      ) : (
        <>
          <MonthChart
            label={label}
            months={data.map(({ month }) => month)}
            amounts={bars.flatMap(({ hasData, top, bottom }) =>
              hasData ? [top, bottom] : [null],
            )}
            height={176}
            top={20}
            rowsOf={(index) =>
              bars[index].hasData
                ? [
                    ...shown.map(({ id, label, color }) => ({
                      value: formatEuro(data[index][id] ?? 0),
                      name: label,
                      color,
                    })),
                    ...(shown.length > 1
                      ? [
                          {
                            value: formatEuro(bars[index].total),
                            name: 'Total',
                          },
                        ]
                      : []),
                  ]
                : []
            }
          >
            {({ band, x, y }) =>
              bars.map(({ parts, total, top, bottom }, index) => (
                <g key={index}>
                  {parts.map(({ id, color, low, high }) => {
                    if (low === high) return null
                    const [from, to] = low < 0 ? [high, low] : [low, high]
                    const place = {
                      x: x(index),
                      width: Math.min(24, band * 0.8),
                    }
                    // Only the outer end of the whole bar is round.
                    const isEnd = to === top || to === bottom
                    return isEnd ? (
                      <path
                        key={id}
                        className={styles.part}
                        fill={color}
                        d={drawBar({ ...place, from: y(from), to: y(to) })}
                      />
                    ) : (
                      <rect
                        key={id}
                        className={styles.part}
                        fill={color}
                        x={place.x - place.width / 2}
                        width={place.width}
                        y={y(high)}
                        height={y(low) - y(high)}
                      />
                    )
                  })}
                  {total !== 0 && (
                    <text className={styles.total} x={x(index)} y={y(top) - 6}>
                      {formatCompact(total)}
                    </text>
                  )}
                </g>
              ))
            }
          </MonthChart>
          <ChartTable data={data} series={shown} />
        </>
      )}
    </figure>
  )
}
