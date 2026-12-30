import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router'
import { balancesQuery, categoriesQuery } from '../api/queries.ts'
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
  const [filters, setFilters] = useFilters()
  const [adding, setAdding] = useState(false)

  return (
    <Page title="Transactions">
      <Loaded query={categories}>
        {(categories) => (
          <Loaded query={balances}>
            {({ accounts }) => (
              <>
                <div className={styles.actions}>
                  <Link to="/transactions/review">Review uncategorised</Link>
                  <Button onClick={() => setAdding(true)}>
                    Add transaction
                  </Button>
                </div>
                <FilterBar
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
