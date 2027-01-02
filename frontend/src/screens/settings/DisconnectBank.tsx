import { api, load } from '../../api/client.ts'
import { ConfirmDelete } from '../../components/ConfirmDelete.tsx'

type Props = {
  bank: string
  onCancel: () => void
  /** `isOpen` tells if the access could not be ended at the bank. */
  onDone: (isOpen: boolean) => void
}

/** Asks before the app stops reading a bank. */
export function DisconnectBank({ bank, onCancel, onDone }: Props) {
  return (
    <ConfirmDelete
      title={`Disconnect ${bank}?`}
      action="Disconnect"
      canUndo
      remove={() =>
        load(api.POST('/api/v1/bank/disconnect', { body: { bank } }))
      }
      onCancel={onCancel}
      onDeleted={({ is_open }) => onDone(is_open)}
    >
      <p>
        Lillypad stops reading this bank, and ends the access that you gave.
      </p>
      <p>
        Your transactions stay, and so does the last balance. It still counts in
        your total, but it doesn’t change any more.
      </p>
      <p>You can link the bank again at any time.</p>
    </ConfirmDelete>
  )
}
