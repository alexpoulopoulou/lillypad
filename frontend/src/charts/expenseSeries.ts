/** The types of expenses. They have the same colours in every chart. */
export const expenseSeries = [
  { id: 'fixed', label: 'Fixed', color: 'var(--chart-fixed)' },
  { id: 'variable', label: 'Variable', color: 'var(--chart-expenses)' },
  {
    id: 'uncategorised',
    label: 'Uncategorised',
    color: 'var(--chart-uncategorised)',
  },
] as const
