import { Page } from '../components/Page.tsx'
import { PeriodPicker } from '../period/PeriodPicker.tsx'

export function Overview() {
  return (
    <Page title="Overview">
      <PeriodPicker />
    </Page>
  )
}
