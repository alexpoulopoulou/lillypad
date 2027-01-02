import type { Schema } from '../../api/types.ts'
import { GroomingCat } from '../../cat/GroomingCat.tsx'
import { Card } from '../../components/Card.tsx'
import { formatEuro } from '../../format/money.ts'
import styles from './TotalCard.module.css'

type Props = { balances: Schema<'BalancesOverview'> }

/** All the money, and how much of it is for tax and VAT. */
export function TotalCard({ balances: { total, tax } }: Props) {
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
        </dl>
        <GroomingCat className={styles.cat} />
      </div>
    </Card>
  )
}
