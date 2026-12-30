import { type ReactNode, useEffect } from 'react'
import styles from './Page.module.css'

type Props = {
  /** Names the page in the browser tab and for screen readers. */
  title: string
  children?: ReactNode
}

/** The content of one screen. */
export function Page({ title, children }: Props) {
  useEffect(() => {
    document.title = `${title} · Lillypad`
  }, [title])

  return (
    <main className={styles.page}>
      <h1 className={styles.heading}>{title}</h1>
      {children}
    </main>
  )
}
