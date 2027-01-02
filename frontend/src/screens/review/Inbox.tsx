import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router'
import { api, load } from '../../api/client.ts'
import { inboxQuery } from '../../api/queries.ts'
import type { Schema } from '../../api/types.ts'
import { type Group, groupCategories } from '../../categories/groups.ts'
import { Button } from '../../components/Button.tsx'
import { Card } from '../../components/Card.tsx'
import { CheckboxField } from '../../components/Fields.tsx'
import { Empty } from '../../components/States.tsx'
import { useRemember } from '../../remember/useRemember.ts'
import { categoryOf, type Names } from '../transactions/names.ts'
import { TransactionDialog } from '../transactions/TransactionDialog.tsx'
import { TransactionRow } from '../transactions/TransactionRow.tsx'
import styles from './Inbox.module.css'

type Transaction = Schema<'TransactionItem'>

type Props = { page: Schema<'TransactionPage'>; names: Names }

/** Shows the first transaction without a category, and the choices for it. */
export function Inbox({ page, names }: Props) {
  const client = useQueryClient()
  const [skipped, setSkipped] = useState<readonly string[]>([])
  const [opened, setOpened] = useState<{
    transaction: Transaction
    categoryId?: string
  } | null>(null)
  const remember = useRemember()
  // The next transaction starts with a tick again.
  const [forgetful, setForgetful] = useState<string | null>(null)
  const current = page.items.find(({ id }) => !skipped.includes(id))
  const canRemember = current !== undefined && !current.is_manual
  const remembers = current?.id !== forgetful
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
      return canRemember && remembers
        ? remember(id, categoryOf({ category_id }, names))
        : []
    },
    onSuccess: (others, { id }) => {
      const done = [id, ...others]
      // The next one appears at once, before the list has loaded again.
      client.setQueryData(
        inboxQuery.queryKey,
        (old) =>
          old && {
            items: old.items.filter((item) => !done.includes(item.id)),
            total:
              old.total -
              old.items.filter(({ id }) => done.includes(id)).length,
          },
      )
    },
  })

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
        {canRemember && (
          <div className={styles.remember}>
            <CheckboxField
              label="Remember for similar transactions"
              value={remembers}
              onChange={(value) => setForgetful(value ? null : current.id)}
            />
          </div>
        )}
        <div
          role="group"
          aria-label="Choose a category"
          className={styles.categories}
        >
          {groupsFor(current, names.categories).map((group) => (
            <div key={group.name}>
              <p className={styles.group}>{group.name}</p>
              <div className={styles.choices}>
                {group.categories.map((category) => {
                  const { id, name } = category
                  return (
                    <Button
                      key={id}
                      look="quiet"
                      busy={
                        choose.isPending && choose.variables.category_id === id
                      }
                      onClick={() => {
                        // A second click would give the category to the next one.
                        if (choose.isPending) return
                        if (asksAboutVat(current, category)) {
                          setOpened({ transaction: current, categoryId: id })
                          return
                        }
                        choose.mutate({ id: current.id, category_id: id })
                      }}
                    >
                      {name}
                    </Button>
                  )
                })}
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
          <button
            type="button"
            onClick={() => setOpened({ transaction: current })}
          >
            It’s a transfer, a tax payment or something else
          </button>
        </div>
      </Card>
      {opened && (
        <TransactionDialog
          {...opened}
          names={names}
          onClose={() => setOpened(null)}
        />
      )}
    </>
  )
}

/** Puts the likely ones first. The others stay, because of refunds. */
function groupsFor({ amount }: Transaction, categories: Names['categories']) {
  const groups = groupCategories(categories)
  if (amount < 0) return groups
  const isIncome = ({ categories }: Group) => categories[0].type === 'income'
  return groups.toSorted((a, b) => Number(isIncome(b)) - Number(isIncome(a)))
}

/** Tells if the choice needs the form, because one click can't say enough. */
function asksAboutVat(
  { amount }: Transaction,
  { income_source, is_vat }: Schema<'CategoryItem'>,
): boolean {
  return amount > 0 ? income_source === 'freelance' : is_vat
}
