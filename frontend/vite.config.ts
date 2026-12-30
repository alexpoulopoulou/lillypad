import react, { reactCompilerPreset } from '@vitejs/plugin-react'
import babel from '@rolldown/plugin-babel'
import { defineConfig } from 'vitest/config'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), babel({ presets: [reactCompilerPreset()] })],
  // The backend allows files from our own site, and none that are written into
  // another one.
  build: { assetsInlineLimit: 0 },
  server: {
    // Google and Enable Banking only send the browser back to this exact port.
    port: 5173,
    strictPort: true,
    // One site for the browser: the backend refuses changes from another one.
    proxy: { '/api': 'http://127.0.0.1:8000' },
  },
  test: {
    environment: 'jsdom',
    setupFiles: './src/test/setup.ts',
  },
})
