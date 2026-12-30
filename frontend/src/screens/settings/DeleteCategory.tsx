import { useQuery } from '@tanstack/react-query'
import { api, load } from '../../api/client.ts'
import { countQuery } from '../../api/queries.ts'
import type { Schema } from '../../api/types.ts'
import { ConfirmDelete } from '../../components/ConfirmDelete.tsx'

type Props = {
  category: Schema<'CategoryItem'>
  onCancel: () => void
  onDeleted: () => void
}

export function DeleteCategory({ category, onCancel, onDeleted }: Props) {
  const { data: count } = useQuery(countQuery({ category_id: category.id }))

  return (
    <ConfirmDelete
      title={`Delete “${category.name}”?`}
      remove={() =>
        load(
          api.DELETE('/api/v1/categories/{category_id}', {
            params: { path: { category_id: category.id } },
          }),
        )
      }
      onCancel={onCancel}
      onDeleted={onDeleted}
    >
      <p>
        {count === undefined
          ? 'Its transactions become uncategorised.'
          : count === 1
            ? '1 transaction becomes uncategorised.'
            : `${count} transactions become uncategorised.`}
      </p>
      <p>Its rules and its budgets for single months are deleted too.</p>
    </ConfirmDelete>
  )
}
