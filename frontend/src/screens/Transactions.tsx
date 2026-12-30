import { useQuery } from '@tanstack/react-query'
import { balancesQuery, categoriesQuery } from '../api/queries.ts'
import { Loaded } from '../components/Loaded.tsx'
import { Page } from '../components/Page.tsx'
import { TransactionList } from './transactions/TransactionList.tsx'

/** Every transaction, newest first. */
export function Transactions() {
  // A transaction has only the IDs of its category and its account.
  const categories = useQuery(categoriesQuery)
  const balances = useQuery(balancesQuery)

  return (
    <Page title="Transactions">
      <Loaded query={categories}>
        {(categories) => (
          <Loaded query={balances}>
            {({ accounts }) => (
              <TransactionList names={{ categories, accounts }} />
            )}
          </Loaded>
        )}
      </Loaded>
    </Page>
  )
}
