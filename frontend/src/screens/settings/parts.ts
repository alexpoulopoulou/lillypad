/** The parts of Settings, each with its own address. */
export const parts = [
  {
    path: '/settings/accounts',
    label: 'Bank accounts',
    about: 'Link a bank, sync, and name your accounts',
  },
  {
    path: '/settings/categories',
    label: 'Categories',
    about: 'Budgets, and which income is taxable',
  },
  {
    path: '/settings/rules',
    label: 'Rules',
    about: 'Give new transactions a category by their text',
  },
  {
    path: '/settings/figures',
    label: 'Figures',
    about: 'Tax rates, Runway and the start of the month',
  },
] as const
