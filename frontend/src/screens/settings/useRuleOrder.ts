import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api, load } from '../../api/client.ts'
import { rulesQuery } from '../../api/queries.ts'
import type { Schema } from '../../api/types.ts'

type Rule = Schema<'RuleItem'>

/** Moves a rule in the list at once, and back if the backend refuses it. */
export function useRuleOrder(rules: Rule[]) {
  const client = useQueryClient()
  const save = useMutation({
    mutationFn: (order: Rule[]) =>
      load(
        api.PUT('/api/v1/rules/order', {
          body: { rule_ids: order.map(({ id }) => id) },
        }),
      ),
    onMutate: async (order) => {
      // An answer that is on its way still has the old order.
      await client.cancelQueries({ queryKey: rulesQuery.queryKey })
      client.setQueryData(rulesQuery.queryKey, order)
      return { before: rules }
    },
    onError: (_error, _order, context) => {
      if (context) client.setQueryData(rulesQuery.queryKey, context.before)
    },
  })

  const move = (index: number, by: -1 | 1) => {
    const target = index + by
    // Two orders at the same time could arrive in the wrong order.
    if (save.isPending || target < 0 || target >= rules.length) return
    save.mutate(rules.with(index, rules[target]).with(target, rules[index]))
  }

  return { move, error: save.error }
}
