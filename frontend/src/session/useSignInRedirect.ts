import { useQueryClient } from '@tanstack/react-query'
import { useEffect } from 'react'
import { useNavigate } from 'react-router'
import { ApiError } from '../api/errors.ts'

/** Opens the sign-in page when any request says that nobody is signed in. */
export function useSignInRedirect() {
  const client = useQueryClient()
  const navigate = useNavigate()

  useEffect(() => {
    const check = (error: unknown) => {
      if (!(error instanceof ApiError && error.status === 401)) return
      void navigate('/login', { replace: true })
      // Nothing of the last user stays in the memory of the browser.
      client.clear()
    }
    const stops = [
      client.getQueryCache().subscribe((event) => {
        if (event.type === 'updated' && event.action.type === 'error') {
          check(event.action.error)
        }
      }),
      client.getMutationCache().subscribe((event) => {
        if (event.type === 'updated' && event.action.type === 'error') {
          check(event.action.error)
        }
      }),
    ]
    return () => stops.forEach((stop) => stop())
  }, [client, navigate])
}
