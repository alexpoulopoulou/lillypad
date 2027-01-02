import type { ReactNode } from 'react'
import styles from './Card.module.css'

type Props = {
  /** Leave it out if the content has a heading of its own. */
  title?: string
  /** For a card below another heading. */
  level?: 2 | 3
  /** For the place of the card on its screen. */
  className?: string
  children: ReactNode
}

/** A block of a screen. */
export function Card({ title, level = 2, className = '', children }: Props) {
  const Heading = `h${level}` as const
  return (
    <section className={`${styles.card} ${className}`}>
      {title && <Heading className={styles.title}>{title}</Heading>}
      {children}
    </section>
  )
}
