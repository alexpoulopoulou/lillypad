import type { ReactNode } from 'react'
import styles from './Card.module.css'

type Props = {
  /** Leave it out if the content has a heading of its own. */
  title?: string
  /** For the place of the card on its screen. */
  className?: string
  children: ReactNode
}

/** A block of a screen. */
export function Card({ title, className = '', children }: Props) {
  return (
    <section className={`${styles.card} ${className}`}>
      {title && <h2 className={styles.title}>{title}</h2>}
      {children}
    </section>
  )
}
