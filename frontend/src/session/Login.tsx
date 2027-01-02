import { useQueryClient } from '@tanstack/react-query'
import { useEffect } from 'react'
import { useSearchParams } from 'react-router'
import { NappingCat } from '../cat/NappingCat.tsx'
import { Card } from '../components/Card.tsx'
import { usePageTitle } from '../components/usePageTitle.ts'
import { GoogleLogo } from './GoogleLogo.tsx'
import styles from './Login.module.css'

// The first one comes from the app, and the others from the backend.
const errors = new Map([
  ['denied', 'This Google account can’t open Lillypad. Try another one.'],
  ['cancelled', 'You cancelled signing in.'],
  ['failed', 'Signing in didn’t work. Please try again.'],
  ['unavailable', 'Google can’t be reached. Please try again later.'],
])

/** The only page that works without signing in. */
export function Login() {
  usePageTitle('Sign in')
  const [params] = useSearchParams()
  const client = useQueryClient()

  // A screen that was still loading can leave something in the memory of the
  // browser. Here every screen is gone, so nothing comes back after this.
  useEffect(() => client.clear(), [client])

  // Anybody can write a link with another code, so its text is never shown.
  const error = errors.get(params.get('error') ?? '')

  return (
    <main className={styles.page}>
      <Card className={styles.card}>
        <NappingCat className={styles.cat} />
        <div className={styles.content}>
          <h1>Lillypad</h1>
          <p>Everything is calm. Sign in to take a look.</p>
          {error && (
            <p role="alert" className={styles.error}>
              {error}
            </p>
          )}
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
