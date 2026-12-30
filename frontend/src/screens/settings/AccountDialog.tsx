import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'
import { api, load } from '../../api/client.ts'
import { fieldErrors } from '../../api/errors.ts'
import type { Schema } from '../../api/types.ts'
import { Button } from '../../components/Button.tsx'
import { Dialog } from '../../components/Dialog.tsx'
import { SelectField, TextField } from '../../components/Fields.tsx'
import { Form } from '../../components/Form.tsx'
import { Notice } from '../../components/Notice.tsx'
import { scopes } from '../transactions/scopes.ts'

type Props = { account: Schema<'AccountCard'>; onClose: () => void }

export function AccountDialog({ account, onClose }: Props) {
  const [name, setName] = useState(account.name)
  const [scope, setScope] = useState(account.scope)
  const save = useMutation({
    mutationFn: () =>
      load(
        api.PUT('/api/v1/accounts/{account_id}', {
          params: { path: { account_id: account.account_id } },
          body: { name, scope },
        }),
      ),
    onSuccess: onClose,
  })
  const errors = fieldErrors(save.error)

  return (
    <Dialog title="Change account" onClose={onClose}>
      <Form
        onSubmit={() => save.mutate()}
        error={save.error}
        actions={
          <Button type="submit" busy={save.isPending}>
            Save
          </Button>
        }
      >
        <TextField
          label="Name"
          required
          value={name}
          onChange={setName}
          error={errors.name}
        />
        <SelectField
          label="Scope"
          value={scope}
          onChange={(value) =>
            setScope(value === 'business' ? 'business' : 'private')
          }
          error={errors.scope}
          options={scopes}
        />
        {scope !== account.scope && (
          <Notice>
            This also changes the scope of its transactions, except the ones
            that got theirs by hand or from a category.
          </Notice>
        )}
      </Form>
    </Dialog>
  )
}
