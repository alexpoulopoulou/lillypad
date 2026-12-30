import type { ReactNode } from 'react'
import { cream } from './colours.ts'

/** One drawing of the cat. Screen readers skip it, because it is decoration. */
export function Drawing({
  viewBox,
  className,
  children,
}: {
  viewBox: string
  className?: string
  children: ReactNode
}) {
  return (
    <svg
      aria-hidden
      viewBox={viewBox}
      fill="none"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
      // It lies over other things, and must not catch their clicks.
      style={{ pointerEvents: 'none' }}
    >
      {children}
    </svg>
  )
}

/**
 * Fills a shape, and keeps the markings on it inside its edges. Each shape needs
 * a name of its own, because drawings of one page share their ids.
 */
export function Fur({
  name,
  shape,
  children,
}: {
  name: string
  shape: string
  children: ReactNode
}) {
  const id = `cat-${name}`
  return (
    <>
      <clipPath id={id}>
        <path d={shape} />
      </clipPath>
      <path d={shape} fill={cream} />
      <g clipPath={`url(#${id})`}>{children}</g>
    </>
  )
}
