import { useMutation, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { api, load } from '../../api/client.ts'
import { openPage } from '../../api/openPage.ts'
import { countQuery } from '../../api/queries.ts'
import { Button } from '../../components/Button.tsx'
import { DateField, SelectField } from '../../components/Fields.tsx'
import { Form } from '../../components/Form.tsx'
import { scopes } from '../transactions/scopes.ts'
import styles from './Account.module.css'

/** Saves the transactions of a period as a new Google Sheet. */
export function SaveToSheets() {
  const [from, setFrom] = useState('')
  const [to, setTo] = useState('')
  const [scope, setScope] = useState('')
  const isReversed = from !== '' && to !== '' && to < from
  const filters = {
    from: from || undefined,
    to: to || undefined,
    scope: scopes.find(({ value }) => value === scope)?.value,
  }

  const count = useQuery({ ...countQuery(filters), enabled: !isReversed })
  const save = useMutation({
    mutationFn: () => load(api.POST('/api/v1/sheets/start', { body: filters })),
    onSuccess: ({ url }) => openPage(url),
  })

  return (
    <Form
      onSubmit={() => {
        if (!isReversed) save.mutate()
      }}
      error={save.error}
      actions={
        <Button type="submit" busy={save.isPending}>
          Save to Google Sheets
        </Button>
      }
    >
      <p className={styles.about}>
        This makes a new sheet in your Google Drive, which only you can open.
        Leave the days empty to save everything.
      </p>
      <div className={styles.fields}>
        <DateField label="From" value={from} onChange={setFrom} />
        <DateField
          label="To"
          value={to}
          onChange={setTo}
          error={
            isReversed ? 'The last day is before the first one.' : undefined
          }
        />
        <SelectField
          label="Scope"
          value={scope}
          onChange={setScope}
          options={[{ value: '', label: 'All' }, ...scopes]}
        />
      </div>
      {count.data !== undefined && !isReversed && (
        <p role="status">
          {count.data === 1 ? '1 transaction' : `${count.data} transactions`}
        </p>
      )}
    </Form>
  )
}
