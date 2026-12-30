import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'
import { api, load } from '../../api/client.ts'
import { fieldErrors } from '../../api/errors.ts'
import type { Schema } from '../../api/types.ts'
import { Button } from '../../components/Button.tsx'
import { Card } from '../../components/Card.tsx'
import { TextField } from '../../components/Fields.tsx'
import { Form } from '../../components/Form.tsx'
import { categoryOf, type Names } from '../transactions/names.ts'
import { ApplyRule } from './ApplyRule.tsx'
import styles from './RuleOffer.module.css'

type Props = {
  suggestion: Schema<'RuleSuggestion'>
  names: Names
  /** The rule is saved, or not wanted. */
  onDone: () => void
}

/** Offers to treat similar transactions the same from now on. */
export function RuleOffer({ suggestion, names, onDone }: Props) {
  const { match_count: count, ...rule } = suggestion
  const [pattern, setPattern] = useState(rule.pattern)
  const isUnchanged = pattern === rule.pattern
  const save = useMutation({
    mutationFn: () =>
      load(api.POST('/api/v1/rules', { body: { ...rule, pattern } })),
    onSuccess: () => {
      // Then there is nothing to apply it to.
      if (isUnchanged && count === 0) onDone()
    },
  })
  const category = categoryOf(rule, names)

  if (save.data) return <ApplyRule id={save.data.id} onDone={onDone} />

  return (
    <Card title={`Always use “${category}” for these?`}>
      <Form
        onSubmit={() => save.mutate()}
        error={save.error}
        actions={
          <>
            <Button type="submit" busy={save.isPending}>
              Save rule
            </Button>
            <Button look="quiet" onClick={onDone}>
              No, thanks
            </Button>
          </>
        }
      >
        <p className={styles.hint}>
          New transactions with this text in {fields[rule.field ?? 'any']} will
          get the category <strong>{category}</strong>.
        </p>
        <TextField
          label="Text to look for"
          required
          value={pattern}
          onChange={setPattern}
          error={fieldErrors(save.error).pattern}
        />
        {/* The count is only known for the text of the suggestion. */}
        {isUnchanged && (
          <p className={styles.hint}>
            {count === 0
              ? 'No other uncategorised transaction has it.'
              : count === 1
                ? '1 other uncategorised transaction has it.'
                : `${count} other uncategorised transactions have it.`}
          </p>
        )}
      </Form>
    </Card>
  )
}

const fields = {
  any: 'any of their texts',
  description: 'the description',
  counterparty: 'the name of the other side',
}
