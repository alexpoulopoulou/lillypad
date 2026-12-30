import type { ReactNode } from 'react'
import styles from './Page.module.css'
import { usePageTitle } from './usePageTitle.ts'

type Props = {
  /** Names the page in the browser tab and for screen readers. */
  title: string
  children?: ReactNode
}

/** The content of one screen. */
export function Page({ title, children }: Props) {
  usePageTitle(title)

  return (
    <main className={styles.page}>
      <h1 className={styles.heading}>{title}</h1>
      {children}
    </main>
  )
}
