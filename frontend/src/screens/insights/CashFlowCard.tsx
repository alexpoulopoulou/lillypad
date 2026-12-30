import type { Schema } from '../../api/types.ts'
import { CashFlowChart } from '../../charts/CashFlowChart.tsx'
import { Card } from '../../components/Card.tsx'
import styles from './CashFlowCard.module.css'

type Month = Schema<'MonthInfo'>

type Props = { insights: Schema<'Insights'>; className?: string }

export function CashFlowCard({ insights, className }: Props) {
  const { cash_flow: flows, wealth } = insights
  const year = flows[0].month.year
  // The wealth line has every month since tracking began, up to this one. In
  // any other month nothing is known, which is not the same as zero.
  const isTracked = ({ first_day }: Month) =>
    wealth.some(({ month }) => month.first_day === first_day)

  return (
    <Card title={`Monthly cash flow, ${year}`} className={className}>
      <div className={styles.chart}>
        <CashFlowChart
          label="Cash flow"
          data={flows.map((flow) =>
            isTracked(flow.month)
              ? flow
              : { month: flow.month, income: null, expenses: null, net: null },
          )}
        />
      </div>
    </Card>
  )
}
