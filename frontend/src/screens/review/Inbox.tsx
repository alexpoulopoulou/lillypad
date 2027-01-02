import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router'
import { api, load } from '../../api/client.ts'
import { inboxQuery } from '../../api/queries.ts'
import type { Schema } from '../../api/types.ts'
import { groupCategories } from '../../categories/groups.ts'
import { Button } from '../../components/Button.tsx'
import { Card } from '../../components/Card.tsx'
import { Empty } from '../../components/States.tsx'
import type { Names } from '../transactions/names.ts'
import { TransactionDialog } from '../transactions/TransactionDialog.tsx'
import { TransactionRow } from '../transactions/TransactionRow.tsx'
import styles from './Inbox.module.css'
import { RuleOffer } from './RuleOffer.tsx'

type Transaction = Schema<'TransactionItem'>

type Suggestion = Schema<'RuleSuggestion'>

type Props = { page: Schema<'TransactionPage'>; names: Names }

/** Shows the first transaction without a category, and the choices for it. */
export function Inbox({ page, names }: Props) {
  const client = useQueryClient()
  const [skipped, setSkipped] = useState<readonly string[]>([])
  const [opened, setOpened] = useState<Transaction | null>(null)
  const [suggestion, setSuggestion] = useState<Suggestion | null>(null)
  const choose = useMutation({
    mutationFn: async ({
      id,
      category_id,
    }: {
      id: string
      category_id: string
    }) => {
      await load(
        api.PATCH('/api/v1/transactions/{transaction_id}', {
          params: { path: { transaction_id: id } },
          body: { category_id },
        }),
      )
      return findSuggestion(id)
    },
    onSuccess: (suggestion, { id }) => {
      setSuggestion(suggestion)
      // The next one appears at once, before the list has loaded again.
      client.setQueryData(inboxQuery.queryKey, (old) =>
        old?.items.some((item) => item.id === id)
          ? {
              items: old.items.filter((item) => item.id !== id),
              total: old.total - 1,
            }
          : old,
      )
    },
  })

  if (suggestion) {
    return (
      <RuleOffer
        suggestion={suggestion}
        names={names}
        onDone={() => setSuggestion(null)}
      />
    )
  }
  if (names.categories.length === 0) {
    return (
      <Empty message="There are no categories to choose from yet.">
        <Link to="/settings/categories">Add categories</Link>
      </Empty>
    )
  }
  if (page.total === 0) {
    return <Empty message="Every transaction has a category." />
  }
  const current = page.items.find(({ id }) => !skipped.includes(id))
  if (!current) {
    return (
      <Empty message={`You skipped the last ${page.total}.`}>
        <Button look="quiet" onClick={() => setSkipped([])}>
          Start again
        </Button>
      </Empty>
    )
  }

  return (
    <>
      <Card>
        <p className={styles.left} role="status">
          {page.total} {page.total === 1 ? 'transaction' : 'transactions'} left
        </p>
        <TransactionRow transaction={current} names={names} />
        <div
          role="group"
          aria-label="Choose a category"
          className={styles.categories}
        >
          {groupsFor(current, names.categories).map((group) => (
            <div key={group.name}>
              <p className={styles.group}>{group.name}</p>
              <div className={styles.choices}>
                {group.categories.map(({ id, name }) => (
                  <Button
                    key={id}
                    look="quiet"
                    busy={
                      choose.isPending && choose.variables.category_id === id
                    }
                    onClick={() => {
                      // A second click would give the category to the next one.
                      if (choose.isPending) return
                      choose.mutate({ id: current.id, category_id: id })
                    }}
                  >
                    {name}
                  </Button>
                ))}
              </div>
            </div>
          ))}
        </div>
        {choose.error && (
          <p role="alert" className={styles.error}>
            {choose.error.message}
          </p>
        )}
        <div className={styles.other}>
          <button
            type="button"
            onClick={() => {
              choose.reset()
              setSkipped([...skipped, current.id])
            }}
          >
            Skip for now
          </button>
          <button type="button" onClick={() => setOpened(current)}>
            It’s a transfer, a tax payment or something else
          </button>
        </div>
      </Card>
      {opened && (
        <TransactionDialog
          transaction={opened}
          names={names}
          onClose={() => setOpened(null)}
        />
      )}
    </>
  )
}

/** Asks for a rule that fits. Without an answer, there is just no offer. */
async function findSuggestion(id: string): Promise<Suggestion | null> {
  try {
    return await load(
      api.GET('/api/v1/rules/suggestion', {
        params: { query: { transaction_id: id } },
      }),
    )
  } catch {
    // The category is saved, so this isn't worth an error.
    return null
  }
}

/** Puts the likely ones first. The others stay, because of refunds. */
function groupsFor({ amount }: Transaction, categories: Names['categories']) {
  const groups = groupCategories(categories)
  // Income is at the end.
  return amount > 0 ? groups.toReversed() : groups
}
