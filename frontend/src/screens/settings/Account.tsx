import { useQuery } from '@tanstack/react-query'
import { userQuery } from '../../api/queries.ts'
import { Card } from '../../components/Card.tsx'
import { Loaded } from '../../components/Loaded.tsx'
import { SignOut } from '../../session/SignOut.tsx'
import styles from './Account.module.css'
import { SaveToSheets } from './SaveToSheets.tsx'
import { SheetResult } from './SheetResult.tsx'
import { StartFresh } from './StartFresh.tsx'
import { SettingsPage } from './SettingsPage.tsx'

/** Who is signed in, and what they can do with all of their data. */
export function Account() {
  const query = useQuery(userQuery)

  return (
    <SettingsPage title="Account and data">
      <div className={styles.cards}>
        <SheetResult />
        <Card title="Signed in with Google">
          <div className={styles.content}>
            <Loaded query={query}>
              {({ email }) => <p className={styles.email}>{email}</p>}
            </Loaded>
            <div>
              <SignOut />
            </div>
          </div>
        </Card>
        <Card title="Your transactions in Google Sheets">
          <SaveToSheets />
        </Card>
        <Card title="Start fresh">
          <StartFresh />
        </Card>
      </div>
    </SettingsPage>
  )
}
