import { useMutation } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { Button } from './Button.tsx'
import { Dialog } from './Dialog.tsx'
import { Form } from './Form.tsx'

type Props<Result> = {
  title: string
  /** The name of the button. */
  action?: string
  /** Leaves out the warning that it is final. */
  canUndo?: boolean
  /** Asks the backend to delete it. */
  remove: () => Promise<Result>
  onCancel: () => void
  onDeleted: (result: Result) => void
  /** Shows what it is, and what else changes. */
  children: ReactNode
}

/** Asks before it deletes something. */
export function ConfirmDelete<Result>({
  title,
  action = 'Delete',
  canUndo = false,
  remove,
  onCancel,
  onDeleted,
  children,
}: Props<Result>) {
  const removal = useMutation({ mutationFn: remove, onSuccess: onDeleted })

  return (
    <Dialog title={title} onClose={onCancel}>
      <Form
        onSubmit={() => removal.mutate()}
        error={removal.error}
        actions={
          <>
            <Button type="submit" look="danger" busy={removal.isPending}>
              {action}
            </Button>
            <Button look="quiet" onClick={onCancel}>
              Keep it
            </Button>
          </>
        }
      >
        {children}
        {!canUndo && <p>You can’t undo this.</p>}
      </Form>
    </Dialog>
  )
}
