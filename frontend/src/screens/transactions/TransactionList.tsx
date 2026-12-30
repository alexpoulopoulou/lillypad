import { useInfiniteQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { transactionsQuery } from '../../api/queries.ts'
import type { Schema } from '../../api/types.ts'
import { Button } from '../../components/Button.tsx'
import { Card } from '../../components/Card.tsx'
import { Loaded } from '../../components/Loaded.tsx'
import { Empty } from '../../components/States.tsx'
import type { Filters } from './filters.ts'
import type { Names } from './names.ts'
import { TransactionDialog } from './TransactionDialog.tsx'
import styles from './TransactionList.module.css'
import { TransactionRow } from './TransactionRow.tsx'

type Transaction = Schema<'TransactionItem'>

type Props = { filters: Filters; names: Names }

export function TransactionList({ filters, names }: Props) {
  const query = useInfiniteQuery(transactionsQuery(filters))
  const [opened, setOpened] = useState<Transaction | null>(null)
  const { hasNextPage, isFetchingNextPage, isFetchNextPageError } = query

  return (
    <>
      <Loaded query={query}>
        {({ pages }) => {
          const items = pages.flatMap((page) => page.items)
          const { total } = pages[pages.length - 1]
          if (total === 0) {
            const isFiltered = Object.keys(filters).length > 0
            return (
              <Empty
                message={
                  isFiltered
                    ? 'No transaction matches these filters.'
                    : 'No transactions yet.'
                }
              />
            )
          }
          return (
            <Card>
              <ul className={styles.list}>
                {items.map((transaction) => (
                  <li key={transaction.id}>
                    <button
                      type="button"
                      aria-haspopup="dialog"
                      className={styles.item}
                      onClick={() => setOpened(transaction)}
                    >
                      <TransactionRow transaction={transaction} names={names} />
                    </button>
                  </li>
                ))}
              </ul>
              <div className={styles.end}>
                <p>
                  {items.length} of {total}{' '}
                  {total === 1 ? 'transaction' : 'transactions'}
                </p>
                {isFetchNextPageError && (
                  <p role="alert">{query.error?.message}</p>
                )}
                {hasNextPage && (
                  <Button
                    look="quiet"
                    busy={isFetchingNextPage}
                    onClick={() => void query.fetchNextPage()}
                  >
                    Show more
                  </Button>
                )}
              </div>
            </Card>
          )
        }}
      </Loaded>
      {opened && (
        <TransactionDialog
          transaction={opened}
          names={names}
          onClose={() => setOpened(null)}
        />
      )}
    </>
  )
}
