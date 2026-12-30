import { NappingCat } from '../cat/NappingCat.tsx'
import { Card } from '../components/Card.tsx'
import { usePageTitle } from '../components/usePageTitle.ts'
import { GoogleLogo } from './GoogleLogo.tsx'
import styles from './Login.module.css'

/** The only page that works without signing in. */
export function Login() {
  usePageTitle('Sign in')

  return (
    <main className={styles.page}>
      <Card className={styles.card}>
        <NappingCat className={styles.cat} />
        <div className={styles.content}>
          <h1>Lillypad</h1>
          <p>Everything is calm. Sign in to take a look.</p>
          {/* A normal link: it leaves the app, for the backend and then Google. */}
          <a href="/api/v1/auth/login" className={styles.signIn}>
            <GoogleLogo className={styles.logo} />
            Sign in with Google
          </a>
        </div>
      </Card>
    </main>
  )
}
