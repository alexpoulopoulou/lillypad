import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router'
import type { Schema } from '../../api/types.ts'
import { Button } from '../../components/Button.tsx'
import { Card } from '../../components/Card.tsx'
import { Empty } from '../../components/States.tsx'
import { categoryOf } from '../transactions/names.ts'
import styles from './List.module.css'
import { RuleDialog } from './RuleDialog.tsx'
import { ruleFields } from './ruleFields.ts'
import orderStyles from './RuleList.module.css'
import { useRuleOrder } from './useRuleOrder.ts'

type Rule = Schema<'RuleItem'>

type Props = { rules: Rule[]; categories: Schema<'CategoryItem'>[] }

/** The rules, in the order in which they are tried. */
export function RuleList({ rules, categories }: Props) {
  const { move, error } = useRuleOrder(rules)
  const moved = useRef<HTMLButtonElement>(null)
  const [adding, setAdding] = useState(false)
  const [opened, setOpened] = useState<Rule | null>(null)

  // The browser can take the focus away from a button that moves.
  useEffect(() => {
    moved.current?.focus()
    moved.current = null
  }, [rules])

  // A rule can't be there without one.
  if (categories.length === 0) {
    return (
      <Empty message="A rule needs a category, and there are none yet.">
        <Link to="/settings/categories">Add categories</Link>
      </Empty>
    )
  }

  return (
    <>
      <div className={styles.actions}>
        <p className={styles.hint}>
          A new transaction gets the category of the first rule that matches, so
          the order counts.
        </p>
        <Button onClick={() => setAdding(true)}>Add rule</Button>
      </div>
      {error && (
        <p role="alert" className={orderStyles.error}>
          The order is not saved. {error.message}
        </p>
      )}
      {rules.length === 0 ? (
        <Empty message="No rules yet." />
      ) : (
        <Card>
          <ol className={styles.list}>
            {rules.map((rule, index) => (
              <li key={rule.id} className={orderStyles.row}>
                <RuleRow
                  rule={rule}
                  categories={categories}
                  onOpen={() => setOpened(rule)}
                />
                {([-1, 1] as const).map((by) => (
                  <button
                    key={by}
                    type="button"
                    aria-label={`Move “${rule.pattern}” ${by < 0 ? 'up' : 'down'}`}
                    // Unlike `disabled`, this keeps the focus on the button.
                    aria-disabled={index === (by < 0 ? 0 : rules.length - 1)}
                    className={orderStyles.move}
                    onClick={(event) => {
                      moved.current = event.currentTarget
                      move(index, by)
                    }}
                  >
                    {by < 0 ? '↑' : '↓'}
                  </button>
                ))}
              </li>
            ))}
          </ol>
        </Card>
      )}
      {adding && (
        <RuleDialog categories={categories} onClose={() => setAdding(false)} />
      )}
      {opened && (
        <RuleDialog
          rule={opened}
          categories={categories}
          onClose={() => setOpened(null)}
        />
      )}
    </>
  )
}

type RowProps = {
  rule: Rule
  categories: Schema<'CategoryItem'>[]
  onOpen: () => void
}

function RuleRow({ rule, categories, onOpen }: RowProps) {
  return (
    <button
      type="button"
      aria-haspopup="dialog"
      className={`${styles.item} ${orderStyles.rule}`}
      onClick={onOpen}
    >
      <span className={styles.text}>
        <span className={styles.name}>“{rule.pattern}”</span>{' '}
        <span className={styles.muted}>in {ruleFields[rule.field]}</span>
      </span>
      <span className={styles.text}>
        {categoryOf(rule, { categories })}
        {rule.scope &&
          (rule.scope === 'business' ? ' · Business' : ' · Private')}
      </span>
    </button>
  )
}
