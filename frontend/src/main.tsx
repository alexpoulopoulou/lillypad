import '@fontsource-variable/figtree'
import { QueryClientProvider } from '@tanstack/react-query'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router'
import { createQueryClient } from './api/queryClient.ts'
import { App } from './App.tsx'
import { RememberProvider } from './remember/RememberProvider.tsx'
import './styles/base.css'

const queryClient = createQueryClient()

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <RememberProvider>
          <App />
        </RememberProvider>
      </BrowserRouter>
    </QueryClientProvider>
  </StrictMode>,
)
