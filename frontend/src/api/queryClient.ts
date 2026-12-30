import { MutationCache, QueryClient } from '@tanstack/react-query'
import { ApiError } from './errors.ts'

const RETRIES = 2

/** Keeps the loaded data for the screens. */
export function createQueryClient(): QueryClient {
  const client: QueryClient = new QueryClient({
    defaultOptions: {
      queries: {
        retry: (failures, error) => failures < RETRIES && canRecover(error),
        // Moving between screens within a minute doesn't load them again.
        staleTime: 60_000,
      },
    },
    mutationCache: new MutationCache({
      // One transaction can change every figure, so all of them load again. A
      // failed change counts too: the backend may have saved it before the
      // connection was lost.
      onSettled: () => {
        void client.invalidateQueries()
      },
    }),
  })
  return client
}

/** A refused request gets the same answer again. */
function canRecover(error: Error): boolean {
  return !(error instanceof ApiError && error.status < 500)
}
