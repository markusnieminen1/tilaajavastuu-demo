import { CONNECTION_LOST } from '../check/runCheck'

// EventSource can only send GET requests, so the events of a POST are read by hand
export async function* readEvents(body: ReadableStream<Uint8Array>) {
  const reader = body.getReader()
  const decoder = new TextDecoder()
  let unread = ''

  while (true) {
    const { done, value } = await reader.read().catch(() => {
      throw new Error(CONNECTION_LOST)
    })
    if (done) return

    const blocks = (unread + decoder.decode(value, { stream: true })).split('\n\n')
    unread = blocks.pop()!
    // A keep-alive ping has no event
    yield* blocks.filter((block) => block.startsWith('event: ')).map(parseEvent)
  }
}

function parseEvent(block: string) {
  const [type, data] = block.split('\n')
  return { type: type.slice('event: '.length), data: JSON.parse(data.slice('data: '.length)) }
}
