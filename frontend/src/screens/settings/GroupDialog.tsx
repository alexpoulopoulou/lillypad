import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'
import { api, load } from '../../api/client.ts'
import { fieldErrors } from '../../api/errors.ts'
import type { Schema } from '../../api/types.ts'
import { Button } from '../../components/Button.tsx'
import { ConfirmDelete } from '../../components/ConfirmDelete.tsx'
import { Dialog } from '../../components/Dialog.tsx'
import { TextField } from '../../components/Fields.tsx'
import { Form } from '../../components/Form.tsx'

type Props = {
  /** Leave it out to add a new one. */
  group?: Schema<'CategoryGroupItem'>
  onClose: () => void
}

export function GroupDialog({ group, onClose }: Props) {
  const [name, setName] = useState(group?.name ?? '')
  const [deleting, setDeleting] = useState(false)
  const save = useMutation({
    mutationFn: () =>
      group
        ? load(
            api.PUT('/api/v1/category-groups/{group_id}', {
              params: { path: { group_id: group.id } },
              body: { name },
            }),
          )
        : load(api.POST('/api/v1/category-groups', { body: { name } })),
    onSuccess: onClose,
  })

  if (group && deleting) {
    return (
      <ConfirmDelete
        title={`Delete “${group.name}”?`}
        remove={() =>
          load(
            api.DELETE('/api/v1/category-groups/{group_id}', {
              params: { path: { group_id: group.id } },
            }),
          )
        }
        onCancel={() => setDeleting(false)}
        onDeleted={onClose}
      >
        <p>Its categories stay, with their transactions and budgets.</p>
      </ConfirmDelete>
    )
  }

  return (
    <Dialog title={group ? 'Change group' : 'Add group'} onClose={onClose}>
      <Form
        onSubmit={() => save.mutate()}
        error={save.error}
        actions={
          <>
            <Button type="submit" busy={save.isPending}>
              Save
            </Button>
            {group && (
              <Button look="quiet" onClick={() => setDeleting(true)}>
                Delete
              </Button>
            )}
          </>
        }
      >
        <TextField
          label="Name"
          required
          value={name}
          onChange={setName}
          error={fieldErrors(save.error).name}
        />
      </Form>
    </Dialog>
  )
}
