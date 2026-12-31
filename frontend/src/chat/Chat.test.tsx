import { MantineProvider } from '@mantine/core'
import { act, fireEvent, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import { fakeBackend } from '../check/testBackend'
import { NO_ANSWER, type Answer, type AnswerSource } from './askQuestion'
import { Chat } from './Chat'

const user = userEvent.setup()

const source: AnswerSource = {
  number: 1,
  source: 'Tilaajavastuulaki 1233/2006',
  section: '7 §',
  title: 'Selvitysten voimassaolo',
  url: 'https://finlex.fi/laki',
  quote: 'Todistus ei saa olla kolmea kuukautta vanhempi.',
}

const answer: Answer = {
  question: 'Kuinka vanha todistus saa olla?',
  parts: [{ text: 'Enintään kolme kuukautta.', sources: [1, 2] }, { text: ' Pyydä uusi.', sources: [] }],
  sources: [source, { ...source, number: 2, section: '5 §', title: 'Selvitysvelvollisuus' }],
}

function renderChat(run = Promise.resolve('run-1')) {
  render(<Chat run={run} />, { wrapper: MantineProvider })
}

function event(type: string, data: unknown) {
  return `event: ${type}\ndata: ${JSON.stringify(data)}\n\n`
}

function fakeAnswer(body: Answer) {
  const fetch = fakeBackend()
  fetch.mockImplementation(async () => new Response(event('answer', body)))
  return fetch
}

// The test decides when each piece of the answer arrives
async function askWithStream() {
  const { readable, writable } = new TransformStream<Uint8Array, Uint8Array>()
  const writer = writable.getWriter()
  vi.stubGlobal('fetch', async () => new Response(readable))
  renderChat()
  await ask()
  return {
    send: (text: string) => act(() => writer.write(new TextEncoder().encode(text))),
    sendBytes: (bytes: Uint8Array) => act(() => writer.write(bytes)),
    close: () => act(() => writer.close()),
    abort: () => act(() => writer.abort()),
  }
}

function field() {
  return screen.getByRole<HTMLTextAreaElement>('textbox', { name: 'Kysymys' })
}

function askButton() {
  return screen.getByRole<HTMLButtonElement>('button', { name: 'Kysy' })
}

function write(question: string) {
  fireEvent.change(field(), { target: { value: question } })
}

async function ask(question = answer.question) {
  write(question)
  await user.click(askButton())
}

async function showAnswer(changes: Partial<Answer> = {}) {
  fakeAnswer({ ...answer, ...changes })
  renderChat()
  await ask()
  await screen.findByRole('heading', { level: 4 })
}

function sentQuestions(fetch: ReturnType<typeof fakeBackend>) {
  return fetch.mock.calls.map((call) => {
    const [url, options] = call as unknown as [string, RequestInit]
    return [options.method, url, JSON.parse(options.body as string)]
  })
}

test('the trimmed question is sent to the run and the field is cleared after the answer', async () => {
  const fetch = fakeAnswer(answer)
  renderChat()
  await ask('  Kuinka vanha?\n')

  await screen.findByRole('heading', { level: 4 })
  expect(sentQuestions(fetch)).toEqual([
    ['POST', '/api/v1/runs/run-1/questions', { question: 'Kuinka vanha?' }],
  ])
  expect(field().value).toBe('')
})

test('enter sends the question, and shift and enter makes a new line', async () => {
  const fetch = fakeAnswer(answer)
  renderChat()

  await user.type(field(), 'a{Shift>}{Enter}{/Shift}b')
  expect(field().value).toBe('a\nb')
  expect(fetch).not.toHaveBeenCalled()

  await user.type(field(), '{Enter}')
  expect(fetch).toHaveBeenCalledTimes(1)
})

test('enter that confirms a composed character does not send the question', () => {
  const fetch = fakeAnswer(answer)
  renderChat()
  write('kesken')

  fireEvent.keyDown(field(), { key: 'Enter', isComposing: true })
  expect(fetch).not.toHaveBeenCalled()
})

test('the field has the focus after asking with the button', async () => {
  await showAnswer()

  expect(document.activeElement).toBe(field())
})

test('while waiting, the page says so and the question cannot be sent again', async () => {
  const fetch = fakeBackend()
  fetch.mockImplementation(() => new Promise<Response>(() => {}))
  renderChat()
  await ask()

  expect(screen.getByRole('status').textContent).toBe('Haetaan vastausta…')
  expect(askButton().disabled).toBe(true)
  expect(field().readOnly).toBe(true)
  await user.type(field(), '{Enter}')
  expect(fetch).toHaveBeenCalledTimes(1)
})

test('the text appears as it is written and the whole answer replaces it', async () => {
  const { send } = await askWithStream()

  await send(event('text', { text: 'Enintään ' }))
  await screen.findByText('Enintään')
  screen.getByRole('heading', { name: answer.question })
  expect(screen.getByRole('status').textContent).toBe('Haetaan vastausta…')
  expect(screen.queryByText(/ei viitata lähteeseen/)).toBeNull()

  await send(event('text', { text: 'kolme' }))
  const draft = await screen.findByText('Enintään kolme')
  expect(draft.closest('[aria-live]')).toBeNull()

  await send(event('answer', answer))
  await screen.findAllByRole('listitem')
  expect(screen.queryByText('Enintään kolme')).toBeNull()
  expect(screen.getAllByRole('heading', { level: 4 })).toHaveLength(1)
})

test('text written before a search is dropped', async () => {
  const { send } = await askWithStream()

  await send(event('text', { text: 'Haen laista.' }))
  await screen.findByText('Haen laista.')
  await send(event('search', {}) + event('text', { text: 'Enintään' }))

  await screen.findByText('Enintään')
  expect(screen.queryByText(/Haen laista/)).toBeNull()
})

test('events that arrive in pieces and pings between them are read right', async () => {
  const { sendBytes } = await askWithStream()
  const bytes = new TextEncoder().encode(`: ping\n\n${event('text', { text: 'Enintään ää' })}`)

  for (const byte of bytes) await sendBytes(new Uint8Array([byte]))

  await screen.findByText('Enintään ää')
})

test('a failure drops the half answer and keeps the question', async () => {
  const { send } = await askWithStream()
  await send(event('text', { text: 'Puolikas' }))
  await screen.findByText('Puolikas')

  await send(event('failed', { message: 'Lakihaku ei ole käytettävissä.' }))

  expect((await screen.findByRole('alert')).textContent).toBe('Lakihaku ei ole käytettävissä.')
  expect(screen.queryByText('Puolikas')).toBeNull()
  expect(field().value).toBe(answer.question)
})

test.each([
  ['close', NO_ANSWER],
  ['abort', 'Yhteys palvelimeen katkesi.'],
] as const)('a stream that ends early with %s drops the half answer', async (end, message) => {
  const stream = await askWithStream()
  await stream.send(event('text', { text: 'Puolikas' }))
  await screen.findByText('Puolikas')

  await stream[end]()

  expect((await screen.findByRole('alert')).textContent).toBe(message)
  expect(screen.queryByText('Puolikas')).toBeNull()
})

test('an answer shows its marks and what each source says', async () => {
  await showAnswer()

  screen.getByRole('heading', { name: answer.question })
  const [first, second] = screen.getAllByRole('listitem')
  expect(first.textContent).toBe(
    '[1] 7 § Selvitysten voimassaolo”Todistus ei saa olla kolmea kuukautta vanhempi.”Tilaajavastuulaki 1233/2006',
  )
  expect(screen.getByRole('link', { name: 'Lähde 2' }).getAttribute('href')).toBe(`#${second.id}`)
  expect(within(first).getByRole('link').getAttribute('href')).toBe('https://finlex.fi/laki')
  expect(screen.queryByText(/ei viitata lähteeseen/)).toBeNull()
  expect(first.closest('[aria-live="polite"]')).not.toBeNull()
  expect(screen.getByRole('status').textContent).toBe('')
})

test('an answer that cites nothing says so', async () => {
  await showAnswer({ parts: [{ text: 'En löytänyt vastausta.', sources: [] }], sources: [] })

  screen.getByText('En löytänyt vastausta.')
  screen.getByText(/ei viitata lähteeseen/)
  expect(screen.queryByRole('list')).toBeNull()
})

test('a source without a section, title or link still shows its name', async () => {
  await showAnswer({ sources: [{ ...source, section: null, title: null, url: null }] })

  const item = screen.getByRole('listitem')
  expect(item.textContent).toMatch(/^\[1\] ”.*”Tilaajavastuulaki 1233\/2006$/)
  expect(within(item).queryByRole('link')).toBeNull()
})

test('a source from a document shows its page and file name without a link', async () => {
  const page = { source: 'kaupparekisteriote.pdf', section: 'sivu 2', title: null, url: null, quote: 'kumpikin yksin.' }
  await showAnswer({ sources: [{ number: 1, ...page }] })

  const item = screen.getByRole('listitem')
  expect(item.textContent).toBe('[1] sivu 2”kumpikin yksin.”kaupparekisteriote.pdf')
  expect(within(item).queryByRole('link')).toBeNull()
})

test('earlier answers stay visible, oldest first, and marks lead to their own sources', async () => {
  await showAnswer({ question: 'Ensimmäinen' })
  fakeAnswer({ ...answer, question: 'Toinen' })
  await ask()
  await screen.findByRole('heading', { name: 'Toinen' })

  const questions = screen.getAllByRole('heading', { level: 4 })
  expect(questions.map((question) => question.textContent)).toEqual(['Ensimmäinen', 'Toinen'])
  const targets = screen.getAllByRole('link', { name: 'Lähde 1' }).map((link) => link.getAttribute('href'))
  expect(new Set(targets).size).toBe(2)
})

test('HTML in the question, answer and source is shown as text', async () => {
  const html = '<img src=x onerror=alert(1)>'
  await showAnswer({
    question: html,
    parts: [{ text: html, sources: [1] }],
    sources: [{ ...source, source: html, title: html, quote: html }],
  })

  expect(document.querySelector('img')).toBeNull()
  expect(screen.getAllByText(html, { exact: false }).length).toBeGreaterThanOrEqual(5)
})

test('an http address becomes a link', async () => {
  await showAnswer({ sources: [{ ...source, url: 'http://example.com/laki' }] })

  const link = within(screen.getByRole('listitem')).getByRole('link')
  expect(link.getAttribute('href')).toBe('http://example.com/laki')
})

test.each([
  'javascript:alert(1)',
  ' javascript:alert(1)',
  'data:text/html,<script>alert(1)</script>',
  '//example.com',
  'https:javascript',
])('the address %s does not become a link', async (url) => {
  await showAnswer({ sources: [{ ...source, url }] })

  const item = screen.getByRole('listitem')
  within(item).getByText('Tilaajavastuulaki 1233/2006')
  expect(within(item).queryByRole('link')).toBeNull()
})

test.each([
  [409, { detail: 'Tarkistus on kesken.' }, 'Tarkistus on kesken.'],
  [429, { detail: 'Voit kysyä enintään 20 kysymystä.' }, 'Voit kysyä enintään 20 kysymystä.'],
  [503, { detail: 'Haku ei ole käytettävissä.' }, 'Haku ei ole käytettävissä.'],
  [422, { detail: [{ msg: 'too long' }] }, NO_ANSWER],
  [200, null, NO_ANSWER],
])('status %i with %j shows a message and keeps the question', async (status, body, message) => {
  fakeBackend(status, body)
  renderChat()
  await ask()

  expect((await screen.findByRole('alert')).textContent).toBe(message)
  expect(field().value).toBe(answer.question)
  expect(field().readOnly).toBe(false)
  expect(askButton().disabled).toBe(false)
})

test('an error page of the proxy shows a message and keeps the question', async () => {
  vi.stubGlobal('fetch', async () => new Response('<html>', { status: 502 }))
  renderChat()
  await ask()

  expect((await screen.findByRole('alert')).textContent).toBe(NO_ANSWER)
  expect(field().value).toBe(answer.question)
})

test('a lost connection shows a message, which a new try clears', async () => {
  vi.stubGlobal('fetch', async () => {
    throw new TypeError('Failed to fetch')
  })
  renderChat()
  await ask()
  expect((await screen.findByRole('alert')).textContent).toBe('Yhteys palvelimeen katkesi.')

  fakeAnswer(answer)
  await user.click(askButton())
  await screen.findByRole('heading', { level: 4 })
  expect(screen.queryByRole('alert')).toBeNull()
})

test('an empty question cannot be sent', async () => {
  const fetch = fakeAnswer(answer)
  renderChat()
  expect(askButton().disabled).toBe(true)

  await user.type(field(), '   {Enter}')
  expect(askButton().disabled).toBe(true)
  expect(fetch).not.toHaveBeenCalled()
})

test('500 characters can be sent and 501 cannot', async () => {
  const fetch = fakeAnswer(answer)
  renderChat()

  write('ä'.repeat(501))
  screen.getByText('Kysymys on liian pitkä: 501/500 merkkiä.')
  expect(askButton().disabled).toBe(true)
  await user.type(field(), '{Enter}')
  expect(fetch).not.toHaveBeenCalled()

  write('😀'.repeat(500))
  expect(screen.queryByText(/liian pitkä/)).toBeNull()
  await user.click(askButton())
  expect(fetch).toHaveBeenCalledTimes(1)
})

test('an answer shows its own model, tokens and cost', async () => {
  const used = { calls: 2, inputTokens: 1200, outputTokens: 80, costUsd: 0.0032 }

  await showAnswer({ usage: { models: [{ model: 'claude-sonnet-5-6', ...used }], total: used } })

  expect(screen.getByText(/claude-sonnet-5-6: 2 kutsua/)).toBeTruthy()
})
