import type { Schema } from '../../api/types.ts'

type Transaction = Schema<'TransactionItem'>

/** What the IDs of a transaction stand for. */
export type Names = {
  categories: readonly Schema<'CategoryItem'>[]
  accounts: readonly Schema<'AccountCard'>[]
}

export function categoryOf(
  { category_id }: Pick<Transaction, 'category_id'>,
  { categories }: Pick<Names, 'categories'>,
): string {
  if (category_id === null) return 'Uncategorised'
  // It isn't there for a moment after somebody added it in another window.
  return categories.find(({ id }) => id === category_id)?.name ?? '…'
}

export function accountOf(
  { account_id }: Pick<Transaction, 'account_id'>,
  { accounts }: Pick<Names, 'accounts'>,
): string {
  // Only a transaction that was added by hand can be without an account.
  if (account_id === null) return 'Cash'
  return accounts.find((item) => item.account_id === account_id)?.name ?? '…'
}

/** The text that says most about a transaction, and the rest. */
export function describe({
  description,
  counterparty,
}: Pick<Transaction, 'description' | 'counterparty'>): [string, string?] {
  if (description && counterparty) return [description, counterparty]
  return [description || counterparty || 'No description']
}
