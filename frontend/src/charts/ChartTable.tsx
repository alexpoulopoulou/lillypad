import { formatLongMonth } from '../format/dates.ts'
import { formatEuro } from '../format/money.ts'
import styles from './ChartTable.module.css'
import type { MonthAmounts, Series } from './series.ts'

type Props<Id extends string> = {
  data: readonly MonthAmounts<Id>[]
  series: readonly Pick<Series<Id>, 'id' | 'label'>[]
}

/** The numbers of a chart, for people who can't or don't want to read it. */
export function ChartTable<Id extends string>({ data, series }: Props<Id>) {
  return (
    <details className={styles.details}>
      <summary>Show as table</summary>
      <div className={styles.scroll}>
        <table className={styles.table}>
          <thead>
            <tr>
              <th scope="col">Month</th>
              {series.map(({ id, label }) => (
                <th key={id} scope="col">
                  {label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.map((point, index) => (
              <tr key={index}>
                <th scope="row">{formatLongMonth(point.month)}</th>
                {series.map(({ id }) => {
                  const amount = point[id]
                  return (
                    <td key={id}>
                      {amount === null
                        ? '–'
                        : formatEuro(amount, { alwaysShowCents: true })}
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  )
}
