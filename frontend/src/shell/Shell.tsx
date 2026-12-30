import { NavLink, Outlet, useLocation } from 'react-router'
import { CatFace } from '../cat/CatFace.tsx'
import styles from './Shell.module.css'

const screens = [
  { path: '/', label: 'Overview' },
  { path: '/insights', label: 'Insights' },
  { path: '/balances', label: 'Balances' },
  { path: '/transactions', label: 'Transactions' },
  { path: '/settings', label: 'Settings' },
]

// These two show the same period.
const withPeriod = ['/', '/insights']

/** The header and the navigation, around every screen but the sign-in page. */
export function Shell() {
  const { pathname, search } = useLocation()
  const keepsPeriod = (path: string) =>
    withPeriod.includes(pathname) && withPeriod.includes(path)

  return (
    <>
      <header className={styles.header}>
        <div className={styles.bar}>
          <span className={styles.name}>
            <CatFace className={styles.face} />
            Lillypad
          </span>
          <nav aria-label="Screens" className={styles.nav}>
            <ul className={styles.links}>
              {screens.map(({ path, label }) => (
                <li key={path}>
                  {/* It marks itself as the current page for screen readers. */}
                  <NavLink
                    to={{
                      pathname: path,
                      search: keepsPeriod(path) ? search : '',
                    }}
                    end={path === '/'}
                    className={styles.link}
                  >
                    {label}
                  </NavLink>
                </li>
              ))}
            </ul>
          </nav>
        </div>
      </header>
      <Outlet />
    </>
  )
}
