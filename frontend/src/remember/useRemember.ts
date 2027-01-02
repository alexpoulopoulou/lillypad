import { createContext, use } from 'react'

/**
 * Gives similar transactions the category of this one from now on, and says so
 * in a message. It never fails, because the category itself is saved already.
 *
 * Returns the IDs of the other transactions that got the category too.
 */
export type Remember = (
  transactionId: string,
  categoryName: string,
) => Promise<string[]>

export const RememberContext = createContext<Remember | null>(null)

export function useRemember(): Remember {
  const remember = use(RememberContext)
  if (!remember) throw new Error('There is no RememberProvider around this.')
  return remember
}
