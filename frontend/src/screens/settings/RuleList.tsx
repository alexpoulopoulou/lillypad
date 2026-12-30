import type { Schema } from '../../api/types.ts'
import { Card } from '../../components/Card.tsx'
import { Empty } from '../../components/States.tsx'
import { categoryOf } from '../transactions/names.ts'
import styles from './List.module.css'
import { ruleFields } from './ruleFields.ts'

type Rule = Schema<'RuleItem'>

type Props = { rules: Rule[]; categories: Schema<'CategoryItem'>[] }

/** The rules, in the order in which they are tried. */
export function RuleList({ rules, categories }: Props) {
  return (
    <>
      <div className={styles.actions}>
        <p className={styles.hint}>
          A new transaction gets the category of the first rule that matches, so
          the order counts.
        </p>
      </div>
      {rules.length === 0 ? (
        <Empty message="No rules yet." />
      ) : (
        <Card>
          <ol className={styles.list}>
            {rules.map((rule) => (
              <li key={rule.id}>
                <RuleRow rule={rule} categories={categories} />
              </li>
            ))}
          </ol>
        </Card>
      )}
    </>
  )
}

type RowProps = { rule: Rule; categories: Schema<'CategoryItem'>[] }

function RuleRow({ rule, categories }: RowProps) {
  return (
    <div className={styles.item}>
      <span className={styles.text}>
        <span className={styles.name}>“{rule.pattern}”</span>{' '}
        <span className={styles.muted}>in {ruleFields[rule.field]}</span>
      </span>
      <span className={styles.text}>
        {categoryOf(rule, { categories })}
        {rule.scope &&
          (rule.scope === 'business' ? ' · Business' : ' · Private')}
      </span>
    </div>
  )
}
