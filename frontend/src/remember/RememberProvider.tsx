import { useMutation } from '@tanstack/react-query'
import { type ReactNode, useState } from 'react'
import { useLocation } from 'react-router'
import { api, load } from '../api/client.ts'
import type { Schema } from '../api/types.ts'
import { type Remember, RememberContext } from './useRemember.ts'
import styles from './RememberProvider.module.css'

type Message = {
  text: string
  undo?: Schema<'RuleUndo'>
  /** The page that it is about. It goes away with it. */
  page: string
}

/** Remembers categories, and shows what was remembered with a way back. */
export function RememberProvider({ children }: { children: ReactNode }) {
  const { pathname } = useLocation()
  const [message, setMessage] = useState<Message | null>(null)
  const show = (text: string, undo?: Message['undo']) =>
    setMessage({ text, undo, page: pathname })

  const remember: Remember = async (transaction_id, category) => {
    setMessage(null)
    try {
      const { rule, undo } = await load(
        api.POST('/api/v1/rules/remember', { body: { transaction_id } }),
      )
      if (!rule) {
        show('Saved, but it has no text to recognise similar ones by.')
      } else if (undo) {
        show(describe(rule.pattern, category, undo.transactions.length), undo)
      }
      return undo?.transactions.map((item) => item.transaction_id) ?? []
    } catch {
      show('The category is saved, but it couldn’t be remembered.')
      return []
    }
  }

  return (
    <RememberContext value={remember}>
      {children}
      {message?.page === pathname && (
        <MessageBar
          // A new message starts without the error of the last one.
          key={message.undo?.rule_id ?? message.text}
          message={message}
          onUndone={() =>
            show('Undone. Only this transaction has the category.')
          }
          onClose={() => setMessage(null)}
        />
      )}
    </RememberContext>
  )
}

function describe(pattern: string, category: string, count: number): string {
  const text = `“${pattern}” will always be ${category}.`
  if (count === 0) return text
  return `${text} ${count} earlier ${count === 1 ? 'transaction' : 'transactions'} got it too.`
}

type BarProps = { message: Message; onUndone: () => void; onClose: () => void }

function MessageBar({ message: { text, undo }, onUndone, onClose }: BarProps) {
  const forget = useMutation({
    mutationFn: (body: Schema<'RuleUndo'>) =>
      load(api.POST('/api/v1/rules/forget', { body })),
    onSuccess: onUndone,
  })

  return (
    <div className={styles.bar}>
      <div role="status" className={styles.text}>
        {text}
        {forget.error && ` It couldn’t be undone: ${forget.error.message}`}
      </div>
      {undo && (
        <button
          type="button"
          onClick={() => {
            if (!forget.isPending) forget.mutate(undo)
          }}
        >
          Undo
        </button>
      )}
      <button type="button" onClick={onClose}>
        Close
      </button>
    </div>
  )
}
