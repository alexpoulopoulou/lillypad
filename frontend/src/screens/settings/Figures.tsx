import { useQuery } from '@tanstack/react-query'
import { settingsQuery } from '../../api/queries.ts'
import { Card } from '../../components/Card.tsx'
import { Loaded } from '../../components/Loaded.tsx'
import { FiguresForm } from './FiguresForm.tsx'
import { SettingsPage } from './SettingsPage.tsx'

export function Figures() {
  const query = useQuery(settingsQuery)

  return (
    <SettingsPage title="Figures">
      <Loaded query={query}>
        {(settings) => (
          <Card>
            <FiguresForm settings={settings} />
          </Card>
        )}
      </Loaded>
    </SettingsPage>
  )
}
