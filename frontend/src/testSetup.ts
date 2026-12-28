import { cleanup } from '@testing-library/react'
import { afterEach, vi } from 'vitest'

// Mantine needs these, and jsdom doesn't have them
vi.stubGlobal('matchMedia', () => ({
  matches: false,
  addEventListener: () => {},
  removeEventListener: () => {},
}))
vi.stubGlobal('ResizeObserver', class {
  observe() {}
  unobserve() {}
  disconnect() {}
})

afterEach(cleanup)
