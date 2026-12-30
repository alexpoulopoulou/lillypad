import type { Schema } from '../../api/types.ts'
import { type Cents, formatEuro } from '../../format/money.ts'
import styles from './BudgetTable.module.css'

// A few euros over the budget aren't worth a warning.
const TOLERANCE: Cents = 1000

type Props = { budget: Schema<'Budget'> }

/** What was planned and spent in each category. */
export function BudgetTable({ budget }: Props) {
  return (
    <div className={styles.scroll}>
      <table className={styles.table}>
        <thead>
          <tr>
            <th scope="col">Category</th>
            <th scope="col">Planned</th>
            <th scope="col">Actual</th>
            <th scope="col">Remaining</th>
          </tr>
        </thead>
        <tbody>
          {budget.categories.map((category) => (
            <tr key={category.category_id ?? 'uncategorised'}>
              <th scope="row">{category.name ?? 'Uncategorised'}</th>
              <Amounts of={category} />
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr>
            <th scope="row">Total</th>
            <Amounts of={budget.total} />
          </tr>
        </tfoot>
      </table>
    </div>
  )
}

function Amounts({ of }: { of: Schema<'BudgetTotal'> }) {
  const isOverspent = of.remaining < -TOLERANCE
  return (
    <>
      <td>{format(of.planned)}</td>
      <td>{format(of.actual)}</td>
      <td className={isOverspent ? styles.overspent : undefined}>
        {format(of.remaining)}
      </td>
    </>
  )
}

/** The title of the card has the symbol. */
function format(cents: Cents): string {
  return formatEuro(cents, { alwaysShowCents: true, symbol: false })
}
