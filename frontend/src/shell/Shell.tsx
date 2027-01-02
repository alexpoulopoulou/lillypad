import { Link, NavLink, Outlet, useLocation } from 'react-router'
import { CatFace } from '../cat/CatFace.tsx'
import {
  BalancesIcon,
  InsightsIcon,
  OverviewIcon,
  SettingsIcon,
  TransactionsIcon,
} from './icons.tsx'
import styles from './Shell.module.css'

const screens = [
  { path: '/', label: 'Overview', Icon: OverviewIcon },
  { path: '/insights', label: 'Insights', Icon: InsightsIcon },
  { path: '/balances', label: 'Balances', Icon: BalancesIcon },
  { path: '/transactions', label: 'Transactions', Icon: TransactionsIcon },
  { path: '/settings', label: 'Settings', Icon: SettingsIcon },
]

// These two show the same period.
const withPeriod = ['/', '/insights']

/** The menu is always in reach, also far down a page. */
function scrollUp() {
  document.documentElement.scrollTop = 0
}

/** The header and the navigation, around every screen but the sign-in page. */
export function Shell() {
  const { pathname, search } = useLocation()
  const linkTo = (path: string) => {
    const keepsPeriod =
      withPeriod.includes(pathname) && withPeriod.includes(path)
    return { pathname: path, search: keepsPeriod ? search : '' }
  }

  return (
    <>
      <header className={styles.header}>
        <div className={styles.bar}>
          <Link to={linkTo('/')} onClick={scrollUp} className={styles.name}>
            <CatFace className={styles.face} />
            Lillypad
          </Link>
          <nav aria-label="Screens" className={styles.nav}>
            <ul className={styles.links}>
              {screens.map(({ path, label, Icon }) => (
                <li key={path}>
                  {/* It marks itself as the current page for screen readers. */}
                  <NavLink
                    to={linkTo(path)}
                    end={path === '/'}
                    onClick={scrollUp}
                    className={styles.link}
                  >
                    <span className={styles.icon}>
                      <Icon />
                    </span>
                    <span className={styles.label}>{label}</span>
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
