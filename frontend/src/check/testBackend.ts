import { act } from '@testing-library/react'
import { vi } from 'vitest'

// Stands in for EventSource in tests, where the events are sent by hand
export class FakeEventSource extends EventTarget {
  static opened: FakeEventSource[] = []
  onerror: (() => void) | null = null
  isClosed = false
  url: string

  constructor(url: string) {
    super()
    this.url = url
    FakeEventSource.opened.push(this)
  }

  close() {
    this.isClosed = true
  }
}

export function fakeBackend(status = 201, body: unknown = { id: 'run-1' }) {
  FakeEventSource.opened = []
  const fetch = vi.fn(async () => new Response(JSON.stringify(body), { status }))
  vi.stubGlobal('fetch', fetch)
  vi.stubGlobal('EventSource', FakeEventSource)
  return fetch
}

export function sendEvent(type: string, data: unknown) {
  act(() => {
    FakeEventSource.opened[0].dispatchEvent(new MessageEvent(type, { data: JSON.stringify(data) }))
  })
}

export function loseConnection() {
  act(() => FakeEventSource.opened[0].onerror!())
}
