import { Link } from 'react-router'
import { Page } from '../components/Page.tsx'

export function NotFound() {
  return (
    <Page title="Page not found">
      <p>There is no page at this address.</p>
      <Link to="/">Go to Overview</Link>
    </Page>
  )
}
