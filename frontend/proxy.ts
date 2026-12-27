import type { IncomingMessage, ServerResponse } from 'node:http'
import type { ProxyOptions } from 'vite'

// Vite leaves the browser's stream open when the backend dies, so the UI would wait forever
export function closeWithBackend(backendResponse: IncomingMessage, response: ServerResponse) {
  backendResponse.on('close', () => {
    if (!backendResponse.complete) response.destroy()
  })
}

export const apiProxy: ProxyOptions = {
  target: 'http://127.0.0.1:8000',
  configure: (proxy) => {
    proxy.on('proxyRes', (backendResponse, _request, response) =>
      closeWithBackend(backendResponse, response))
  },
}
