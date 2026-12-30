import { Link } from 'react-router'
import { Card } from '../components/Card.tsx'
import { Page } from '../components/Page.tsx'
import { SignOut } from '../session/SignOut.tsx'
import { parts } from './settings/parts.ts'
import styles from './Settings.module.css'

export function Settings() {
  return (
    <Page title="Settings">
      <Card className={styles.parts}>
        <ul>
          {parts.map(({ path, label, about }) => (
            <li key={path}>
              <Link to={path}>
                <strong>{label}</strong> <span>{about}</span>
              </Link>
            </li>
          ))}
        </ul>
      </Card>
      <SignOut />
    </Page>
  )
}
