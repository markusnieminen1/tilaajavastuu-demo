import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'
import { apiProxy } from './proxy.ts'

// https://vite.dev/config/
export default defineConfig({
  devtools: {
    // Remove this `apply` property to enable devtools for build as well
    apply: 'serve',
  },
  plugins: [react()],
  server: {
    proxy: { '/api': apiProxy },
  },
  test: {
    css: true,
    environment: 'jsdom',
    setupFiles: './src/testSetup.ts',
  },
})
