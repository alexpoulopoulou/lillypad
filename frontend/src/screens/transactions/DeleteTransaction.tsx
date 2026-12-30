import { useMutation } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { api, load } from '../../api/client.ts'
import { Button } from '../../components/Button.tsx'
import { Dialog } from '../../components/Dialog.tsx'
import { Form } from '../../components/Form.tsx'

type Props = {
  id: string
  onCancel: () => void
  onDeleted: () => void
  /** Shows which transaction it is. */
  children: ReactNode
}

/** Asks before it deletes a manual transaction. */
export function DeleteTransaction({
  id,
  onCancel,
  onDeleted,
  children,
}: Props) {
  const remove = useMutation({
    mutationFn: () =>
      load(
        api.DELETE('/api/v1/transactions/{transaction_id}', {
          params: { path: { transaction_id: id } },
        }),
      ),
    onSuccess: onDeleted,
  })

  return (
    <Dialog title="Delete this transaction?" onClose={onCancel}>
      {children}
      <Form
        onSubmit={() => remove.mutate()}
        error={remove.error}
        actions={
          <>
            <Button type="submit" look="danger" busy={remove.isPending}>
              Delete
            </Button>
            <Button look="quiet" onClick={onCancel}>
              Keep it
            </Button>
          </>
        }
      >
        <p>You can’t undo this.</p>
      </Form>
    </Dialog>
  )
}
