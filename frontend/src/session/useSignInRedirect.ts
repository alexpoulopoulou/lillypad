import { useQueryClient } from '@tanstack/react-query'
import { useEffect } from 'react'
import { useNavigate } from 'react-router'
import { ApiError } from '../api/errors.ts'

/**
 * Opens the sign-in page when any request says that nobody is signed in, or that
 * this account can't use the app.
 */
export function useSignInRedirect() {
  const client = useQueryClient()
  const navigate = useNavigate()

  useEffect(() => {
    const leave = (address: string) => {
      void navigate(address, { replace: true })
      // Nothing of the last user stays in the memory of the browser.
      client.clear()
    }
    const stops = [
      client.getQueryCache().subscribe((event) => {
        if (event.type !== 'updated' || event.action.type !== 'error') return
        const status = getStatus(event.action.error)
        if (status === 401) leave('/login')
        if (status === 403) leave('/login?error=denied')
      }),
      client.getMutationCache().subscribe((event) => {
        if (event.type !== 'updated' || event.action.type !== 'error') return
        // The status 403 can also mean that a change came from another site, so
        // it doesn't count here. The data loads again after a failed change, and
        // that says if the account is the problem.
        if (getStatus(event.action.error) === 401) leave('/login')
      }),
    ]
    return () => stops.forEach((stop) => stop())
  }, [client, navigate])
}

function getStatus(error: unknown): number | undefined {
  return error instanceof ApiError ? error.status : undefined
}
