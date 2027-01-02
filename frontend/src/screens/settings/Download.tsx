import { useMutation, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { api, load } from '../../api/client.ts'
import { countQuery } from '../../api/queries.ts'
import { Button } from '../../components/Button.tsx'
import { DateField, SelectField } from '../../components/Fields.tsx'
import { Form } from '../../components/Form.tsx'
import { scopes } from '../transactions/scopes.ts'
import styles from './Account.module.css'
import { saveFile } from './saveFile.ts'

/** Saves the transactions of a period as an Excel file. */
export function Download() {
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
  const download = useMutation({
    mutationFn: () =>
      load(
        api.GET('/api/v1/transactions/export', {
          params: { query: filters },
          parseAs: 'blob',
        }),
      ),
    onSuccess: (file) => saveFile(file, 'lillypad-transactions.xlsx'),
  })

  return (
    <Form
      onSubmit={() => {
        if (!isReversed) download.mutate()
      }}
      error={download.error}
      actions={
        <Button type="submit" busy={download.isPending}>
          Download for Excel
        </Button>
      }
    >
      <p className={styles.about}>
        Leave the days empty to get everything, for example as a copy of your
        own.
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
