// @vitest-environment node
import { EventEmitter } from 'node:events'
import type { IncomingMessage, ServerResponse } from 'node:http'
import { expect, test, vi } from 'vitest'
import { closeWithBackend } from './proxy.ts'

function closeBackendResponse(complete: boolean) {
  const backendResponse = Object.assign(new EventEmitter(), { complete })
  const response = { destroy: vi.fn() }
  closeWithBackend(backendResponse as IncomingMessage, response as unknown as ServerResponse)
  backendResponse.emit('close')
  return response
}

test('the browser connection is closed when the backend response is cut off', () => {
  expect(closeBackendResponse(false).destroy).toHaveBeenCalled()
})

test('a complete response is left to end normally', () => {
  expect(closeBackendResponse(true).destroy).not.toHaveBeenCalled()
})
