import { QueryClientProvider } from '@tanstack/react-query'
import { render } from '@testing-library/react'
import type { ReactNode } from 'react'
import { MemoryRouter } from 'react-router'
import { createQueryClient } from '../api/queryClient.ts'
import { RememberProvider } from '../remember/RememberProvider.tsx'

/** Renders a part of the app with everything around it that it needs. */
export function renderApp(content: ReactNode, path = '/') {
  const client = createQueryClient()
  // The tests of an error don't wait for the attempts after it.
  client.setDefaultOptions({
    queries: { ...client.getDefaultOptions().queries, retryDelay: 0 },
  })
  const result = render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[path]}>
        <RememberProvider>{content}</RememberProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  )
  return { ...result, client }
}
