import { useQuery } from '@tanstack/react-query'
import { balancesQuery } from '../../api/queries.ts'
import { Loaded } from '../../components/Loaded.tsx'
import { Empty } from '../../components/States.tsx'
import { BankCard } from './BankCard.tsx'
import styles from './List.module.css'
import { SettingsPage } from './SettingsPage.tsx'

/** The accounts of each bank, and if the app can still read them. */
export function Accounts() {
  const query = useQuery(balancesQuery)

  return (
    <SettingsPage title="Bank accounts">
      <Loaded query={query} className={styles.cards}>
        {({ accounts }) => {
          const banks = [...new Set(accounts.map(({ bank }) => bank))]
          if (banks.length === 0) {
            return <Empty message="No bank is linked yet." />
          }
          return banks.map((bank) => (
            <BankCard
              key={bank}
              bank={bank}
              accounts={accounts.filter((account) => account.bank === bank)}
            />
          ))
        }}
      </Loaded>
    </SettingsPage>
  )
}
