import { useQuery } from '@tanstack/react-query'
import { useId, useState } from 'react'
import { Link } from 'react-router'
import { balancesQuery, categoriesQuery, countQuery } from '../api/queries.ts'
import { Button } from '../components/Button.tsx'
import { Loaded } from '../components/Loaded.tsx'
import { Page } from '../components/Page.tsx'
import { AddTransaction } from './transactions/AddTransaction.tsx'
import { FilterBar } from './transactions/FilterBar.tsx'
import { TransactionList } from './transactions/TransactionList.tsx'
import { useFilters } from './transactions/useFilters.ts'
import styles from './Transactions.module.css'

/** Every transaction, newest first. */
export function Transactions() {
  // A transaction has only the IDs of its category and its account.
  const categories = useQuery(categoriesQuery)
  const balances = useQuery(balancesQuery)
  const { data: waiting } = useQuery(countQuery({ uncategorised: true }))
  const [filters, setFilters] = useFilters()
  const [adding, setAdding] = useState(false)
  const [showsFilters, setShowsFilters] = useState(false)
  const filtersId = useId()
  const filterCount = Object.keys(filters).length

  return (
    <Page title="Transactions">
      <Loaded query={categories}>
        {(categories) => (
          <Loaded query={balances}>
            {({ accounts }) => (
              <>
                <div className={styles.actions}>
                  <div className={styles.filters}>
                    <Button
                      look="quiet"
                      aria-expanded={showsFilters}
                      aria-controls={filtersId}
                      onClick={() => setShowsFilters(!showsFilters)}
                    >
                      Filters{filterCount > 0 && ` (${filterCount})`}
                    </Button>
                  </div>
                  {waiting !== 0 && (
                    <Link
                      to="/transactions/review"
                      aria-label={
                        waiting === undefined
                          ? undefined
                          : `Review ${waiting} without a category`
                      }
                      className={styles.review}
                    >
                      Review{' '}
                      {waiting !== undefined && (
                        <span className={styles.count}>{waiting}</span>
                      )}
                    </Link>
                  )}
                  <Button onClick={() => setAdding(true)}>
                    Add transaction
                  </Button>
                </div>
                <FilterBar
                  id={filtersId}
                  isOpen={showsFilters}
                  filters={filters}
                  onChange={setFilters}
                  names={{ categories, accounts }}
                />
                <TransactionList
                  filters={filters}
                  names={{ categories, accounts }}
                />
                {adding && (
                  <AddTransaction
                    names={{ categories, accounts }}
                    onClose={() => setAdding(false)}
                  />
                )}
              </>
            )}
          </Loaded>
        )}
      </Loaded>
    </Page>
  )
}
