import { useQuery } from '@tanstack/react-query'
import { Outlet } from 'react-router'
import { ApiError } from '../api/errors.ts'
import { settingsQuery } from '../api/queries.ts'
import { LoadError, Loading } from '../components/States.tsx'

/**
 * Shows the screens to a signed-in user only.
 *
 * It loads the settings, which are small, to find out. The backend protects the
 * data itself: this only prevents that an empty screen appears for a moment.
 */
export function SignedIn() {
  const { data, error, isFetching, refetch } = useQuery(settingsQuery)

  if (data) return <Outlet />
  // After these errors, the sign-in page is about to open.
  const isLeaving =
    error instanceof ApiError && [401, 403].includes(error.status)
  if (!error || isLeaving) {
    return <Loading />
  }
  return (
    <main>
      <LoadError
        error={error}
        retrying={isFetching}
        onRetry={() => void refetch()}
      />
    </main>
  )
}
