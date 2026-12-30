import { useQuery } from '@tanstack/react-query'
import { categoriesQuery, rulesQuery } from '../../api/queries.ts'
import { Loaded } from '../../components/Loaded.tsx'
import { RuleList } from './RuleList.tsx'
import { SettingsPage } from './SettingsPage.tsx'

export function Rules() {
  const categories = useQuery(categoriesQuery)
  const rules = useQuery(rulesQuery)

  return (
    <SettingsPage title="Rules">
      <Loaded query={categories}>
        {(categories) => (
          <Loaded query={rules}>
            {(rules) => <RuleList rules={rules} categories={categories} />}
          </Loaded>
        )}
      </Loaded>
    </SettingsPage>
  )
}
