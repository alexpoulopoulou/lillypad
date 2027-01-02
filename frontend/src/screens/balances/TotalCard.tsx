import type { Schema } from '../../api/types.ts'
import { GroomingCat } from '../../cat/GroomingCat.tsx'
import { Card } from '../../components/Card.tsx'
import { formatEuro } from '../../format/money.ts'
import styles from './TotalCard.module.css'

type Props = { balances: Schema<'BalancesOverview'> }

/**
 * All the money in the accounts, and how much of it is for tax and VAT. Cash is
 * apart, because it isn't in the total.
 */
export function TotalCard({ balances: { total, tax, cash } }: Props) {
  return (
    <Card title="Total balance">
      <p className={styles.amount}>{formatEuro(total)}</p>
      <div className={styles.lower}>
        <dl className={styles.parts}>
          <div>
            <dt>Set aside for tax</dt>
            <dd>{formatEuro(tax.set_aside)}</dd>
          </div>
          {tax.vat > 0 && (
            <div>
              <dt>Set aside for VAT</dt>
              <dd>{formatEuro(tax.vat)}</dd>
            </div>
          )}
          <div>
            <dt>Yours to use</dt>
            <dd>{formatEuro(tax.yours_to_use)}</dd>
          </div>
          <div>
            <dt>Cash</dt>
            <dd>{formatEuro(cash)}</dd>
          </div>
        </dl>
        <GroomingCat className={styles.cat} />
      </div>
    </Card>
  )
}
