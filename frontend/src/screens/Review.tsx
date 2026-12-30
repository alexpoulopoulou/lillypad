import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router'
import { balancesQuery, categoriesQuery, inboxQuery } from '../api/queries.ts'
import { Loaded } from '../components/Loaded.tsx'
import { Page } from '../components/Page.tsx'
import { Inbox } from './review/Inbox.tsx'
import styles from './Review.module.css'

/** Gives a category to one uncategorised transaction after the other. */
export function Review() {
  const categories = useQuery(categoriesQuery)
  const balances = useQuery(balancesQuery)
  const inbox = useQuery(inboxQuery)

  return (
    <Page title="Review">
      <p className={styles.back}>
        <Link to="/transactions">All transactions</Link>
      </p>
      <Loaded query={categories}>
        {(categories) => (
          <Loaded query={balances}>
            {({ accounts }) => (
              <Loaded query={inbox}>
                {(page) => (
                  <Inbox page={page} names={{ categories, accounts }} />
                )}
              </Loaded>
            )}
          </Loaded>
        )}
      </Loaded>
    </Page>
  )
}
