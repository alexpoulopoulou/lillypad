import type { ReactNode } from 'react'

// Drawn on a square of 24, with lines and no fill.

function Icon({ children }: { children: ReactNode }) {
  return (
    <svg
      aria-hidden
      viewBox="0 0 24 24"
      width="24"
      height="24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.75}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {children}
    </svg>
  )
}

/** A house: where everything starts. */
export function OverviewIcon() {
  return (
    <Icon>
      <path d="M4 11 12 4l8 7v8a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1Z" />
      <path d="M9.5 20v-6h5v6" />
    </Icon>
  )
}

/** A line that goes up. */
export function InsightsIcon() {
  return (
    <Icon>
      <path d="M4 4v15a1 1 0 0 0 1 1h15" />
      <path d="m8 15 3.5-4 3 2.5L20 7" />
    </Icon>
  )
}

/** A wallet. */
export function BalancesIcon() {
  return (
    <Icon>
      <path d="M18 8V6a1 1 0 0 0-1-1H6a2 2 0 0 0 0 4h13a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H6a2 2 0 0 1-2-2V7" />
      <path d="M16 14.5v.01" strokeWidth={2.5} />
    </Icon>
  )
}

/** Money that comes and goes. */
export function TransactionsIcon() {
  return (
    <Icon>
      <path d="M4 8.5h16l-4-4" />
      <path d="M20 15.5H4l4 4" />
    </Icon>
  )
}

/** Sliders. */
export function SettingsIcon() {
  return (
    <Icon>
      <path d="M4 7h9M19 7h1M4 17h1M11 17h9" />
      <circle cx="16" cy="7" r="2.5" />
      <circle cx="8" cy="17" r="2.5" />
    </Icon>
  )
}
