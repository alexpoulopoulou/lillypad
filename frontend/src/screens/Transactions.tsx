import { useQuery } from '@tanstack/react-query'
import { balancesQuery, categoriesQuery } from '../api/queries.ts'
import { Loaded } from '../components/Loaded.tsx'
import { Page } from '../components/Page.tsx'
import { FilterBar } from './transactions/FilterBar.tsx'
import { TransactionList } from './transactions/TransactionList.tsx'
import { useFilters } from './transactions/useFilters.ts'

/** Every transaction, newest first. */
export function Transactions() {
  // A transaction has only the IDs of its category and its account.
  const categories = useQuery(categoriesQuery)
  const balances = useQuery(balancesQuery)
  const [filters, setFilters] = useFilters()

  return (
    <Page title="Transactions">
      <Loaded query={categories}>
        {(categories) => (
          <Loaded query={balances}>
            {({ accounts }) => (
              <>
                <FilterBar
                  filters={filters}
                  onChange={setFilters}
                  names={{ categories, accounts }}
                />
                <TransactionList
                  filters={filters}
                  names={{ categories, accounts }}
                />
              </>
            )}
          </Loaded>
        )}
      </Loaded>
    </Page>
  )
}
