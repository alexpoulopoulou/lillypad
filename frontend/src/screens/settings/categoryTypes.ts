import type { Schema } from '../../api/types.ts'

type Category = Schema<'CategoryItem'>

export const types: { value: Category['type']; label: string }[] = [
  { value: 'fixed', label: 'Fixed' },
  { value: 'variable', label: 'Variable' },
  { value: 'income', label: 'Income' },
]

export const sources: {
  value: NonNullable<Category['income_source']>
  label: string
}[] = [
  { value: 'employer', label: 'Employer' },
  { value: 'freelance', label: 'Freelance' },
  { value: 'other', label: 'Other' },
]
