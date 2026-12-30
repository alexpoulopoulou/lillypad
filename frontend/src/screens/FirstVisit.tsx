import { useQuery } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { Link } from 'react-router'
import { balancesQuery, countQuery } from '../api/queries.ts'
import { Empty } from '../components/States.tsx'

type Props = {
  /** The figures, which would all be zero on the first visit. */
  children: ReactNode
}

/** Shows how to start for as long as there is nothing to show. */
export function FirstVisit({ children }: Props) {
  const { data: balances } = useQuery(balancesQuery)
  const hasNoAccount = balances?.accounts.length === 0
  // Transactions that were added by hand have figures too.
  const { data: count } = useQuery({
    ...countQuery({}),
    enabled: hasNoAccount,
  })

  if (!hasNoAccount || count !== 0) return children
  return (
    <Empty message="No bank is linked yet, so there is nothing to show.">
      <Link to="/settings/accounts">Link a bank</Link>
    </Empty>
  )
}
