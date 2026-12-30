import { useInfiniteQuery } from '@tanstack/react-query'
import { transactionsQuery } from '../../api/queries.ts'
import { Card } from '../../components/Card.tsx'
import { Loaded } from '../../components/Loaded.tsx'
import { Empty } from '../../components/States.tsx'
import type { Names } from './names.ts'
import styles from './TransactionList.module.css'
import { TransactionRow } from './TransactionRow.tsx'

type Props = { names: Names }

export function TransactionList({ names }: Props) {
  const query = useInfiniteQuery(transactionsQuery())

  return (
    <Loaded query={query}>
      {({ pages }) =>
        pages[0].total === 0 ? (
          <Empty message="No transactions yet." />
        ) : (
          <Card>
            <ul className={styles.list}>
              {pages
                .flatMap(({ items }) => items)
                .map((transaction) => (
                  <li key={transaction.id}>
                    <TransactionRow transaction={transaction} names={names} />
                  </li>
                ))}
            </ul>
          </Card>
        )
      }
    </Loaded>
  )
}
