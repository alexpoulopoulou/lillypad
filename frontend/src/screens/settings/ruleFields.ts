import type { Schema } from '../../api/types.ts'

/** Where a rule looks for its text, as a part of a sentence. */
export const ruleFields: Record<Schema<'RuleField'>, string> = {
  any: 'any of their texts',
  description: 'the description',
  counterparty: 'the name of the other side',
}
