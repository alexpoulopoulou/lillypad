import { categoryOptions } from '../../categories/groups.ts'
import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'
import { api, load } from '../../api/client.ts'
import { fieldErrors } from '../../api/errors.ts'
import type { Schema } from '../../api/types.ts'
import { Button } from '../../components/Button.tsx'
import { ConfirmDelete } from '../../components/ConfirmDelete.tsx'
import { Dialog } from '../../components/Dialog.tsx'
import { SelectField, TextField } from '../../components/Fields.tsx'
import { Form } from '../../components/Form.tsx'
import { scopes } from '../transactions/scopes.ts'

const fields = [
  { value: 'any', label: 'Any text' },
  { value: 'description', label: 'Description' },
  { value: 'counterparty', label: 'Paid to or received from' },
] as const

type Props = {
  /** Leave it out to add a new one. */
  rule?: Schema<'RuleItem'>
  categories: Schema<'CategoryItem'>[]
  onClose: () => void
}

export function RuleDialog({ rule, categories, onClose }: Props) {
  const [pattern, setPattern] = useState(rule?.pattern ?? '')
  const [field, setField] = useState<string>(rule?.field ?? 'any')
  const [categoryId, setCategoryId] = useState(rule?.category_id ?? '')
  const [scope, setScope] = useState<string>(rule?.scope ?? '')
  const save = useMutation({
    mutationFn: () => {
      const body: Schema<'RuleInput'> = {
        pattern,
        field: fields.find(({ value }) => value === field)?.value ?? 'any',
        category_id: categoryId,
        scope: scopes.find(({ value }) => value === scope)?.value ?? null,
      }
      return load(
        rule
          ? api.PUT('/api/v1/rules/{rule_id}', {
              params: { path: { rule_id: rule.id } },
              body,
            })
          : api.POST('/api/v1/rules', { body }),
      )
    },
    onSuccess: onClose,
  })
  const [deleting, setDeleting] = useState(false)
  const errors = fieldErrors(save.error)

  if (rule && deleting) {
    return (
      <ConfirmDelete
        title="Delete this rule?"
        remove={() =>
          load(
            api.DELETE('/api/v1/rules/{rule_id}', {
              params: { path: { rule_id: rule.id } },
            }),
          )
        }
        onCancel={() => setDeleting(false)}
        onDeleted={onClose}
      >
        <p>
          The rule looks for “{rule.pattern}”. Transactions that already have a
          category keep it.
        </p>
      </ConfirmDelete>
    )
  }

  return (
    <Dialog title={rule ? 'Change rule' : 'Add rule'} onClose={onClose}>
      <Form
        onSubmit={() => save.mutate()}
        error={save.error}
        actions={
          <>
            <Button type="submit" busy={save.isPending}>
              Save
            </Button>
            {rule && (
              <Button look="quiet" onClick={() => setDeleting(true)}>
                Delete
              </Button>
            )}
          </>
        }
      >
        <TextField
          label="Text to look for"
          required
          value={pattern}
          onChange={setPattern}
          error={errors.pattern}
        />
        <SelectField
          label="Where"
          value={field}
          onChange={setField}
          error={errors.field}
          options={fields}
        />
        <SelectField
          label="Category"
          required
          value={categoryId}
          onChange={setCategoryId}
          error={errors.category_id}
          options={[
            { value: '', label: 'Choose one' },
            // A rule can't know which invoices a VAT payment is for.
            ...categoryOptions(categories.filter(({ is_vat }) => !is_vat)),
          ]}
        />
        <SelectField
          label="Scope"
          value={scope}
          onChange={setScope}
          error={errors.scope}
          options={[
            { value: '', label: 'Same as the category or the account' },
            ...scopes,
          ]}
        />
      </Form>
    </Dialog>
  )
}
