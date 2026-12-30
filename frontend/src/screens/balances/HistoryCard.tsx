import { useState } from 'react'
import type { Schema } from '../../api/types.ts'
import { AreaChart } from '../../charts/AreaChart.tsx'
import { Card } from '../../components/Card.tsx'
import { ChoiceButtons } from '../../components/FilterButtons.tsx'
import styles from './HistoryCard.module.css'

const views = [
  { id: 'total', label: 'All' },
  { id: 'business', label: 'Business' },
  { id: 'private', label: 'Private' },
] as const

type View = (typeof views)[number]['id']

type Props = { history: Schema<'BalanceMonth'>[] }

export function HistoryCard({ history }: Props) {
  const [view, setView] = useState<View>('total')

  return (
    <Card title="Balance at the end of each month, last 12 months">
      <div className={styles.filter}>
        <ChoiceButtons
          label="Accounts to show"
          options={views}
          value={view}
          onChange={setView}
        />
      </div>
      <AreaChart
        label="Balance"
        name={views.find(({ id }) => id === view)?.label}
        data={history.map(({ month, amount }) => ({
          month,
          total: amount && amount[view],
        }))}
      />
    </Card>
  )
}
