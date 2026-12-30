import type { ReactNode } from 'react'
import { Link, NavLink } from 'react-router'
import { Page } from '../../components/Page.tsx'
import { parts } from './parts.ts'
import styles from './SettingsPage.module.css'

type Props = { title: string; children?: ReactNode }

/** One part of Settings, with the way to the others. */
export function SettingsPage({ title, children }: Props) {
  return (
    <Page title={title}>
      <p className={styles.back}>
        <Link to="/settings">All settings</Link>
      </p>
      <nav aria-label="Parts of Settings" className={styles.parts}>
        {parts.map(({ path, label }) => (
          <NavLink key={path} to={path}>
            {label}
          </NavLink>
        ))}
      </nav>
      {children}
    </Page>
  )
}
