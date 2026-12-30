import { useMutation } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { Button } from './Button.tsx'
import { Dialog } from './Dialog.tsx'
import { Form } from './Form.tsx'

type Props = {
  title: string
  /** Asks the backend to delete it. */
  remove: () => Promise<unknown>
  onCancel: () => void
  onDeleted: () => void
  /** Shows what it is, and what else changes. */
  children: ReactNode
}

/** Asks before it deletes something. */
export function ConfirmDelete({
  title,
  remove,
  onCancel,
  onDeleted,
  children,
}: Props) {
  const removal = useMutation({ mutationFn: remove, onSuccess: onDeleted })

  return (
    <Dialog title={title} onClose={onCancel}>
      <Form
        onSubmit={() => removal.mutate()}
        error={removal.error}
        actions={
          <>
            <Button type="submit" look="danger" busy={removal.isPending}>
              Delete
            </Button>
            <Button look="quiet" onClick={onCancel}>
              Keep it
            </Button>
          </>
        }
      >
        {children}
        <p>You can’t undo this.</p>
      </Form>
    </Dialog>
  )
}
