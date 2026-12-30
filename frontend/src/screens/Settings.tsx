import { Page } from '../components/Page.tsx'
import { SignOut } from '../session/SignOut.tsx'

export function Settings() {
  return (
    <Page title="Settings">
      <SignOut />
    </Page>
  )
}
