import { expect, test, vi } from 'vitest'
import { CONNECTION_LOST, createRun, START_FAILED, startCheck, UploadRefused } from './runCheck'
import { fakeBackend, FakeEventSource } from './testBackend'

const files = [new File(['a'], 'vero.pdf'), new File(['b'], 'elake.pdf')]

test('the run is created with every file and nothing else', async () => {
  const fetch = fakeBackend()

  await expect(createRun(files)).resolves.toBe('run-1')

  const [url, options] = fetch.mock.calls[0] as unknown as [string, RequestInit]
  const form = options.body as FormData
  expect(url).toBe('/api/v1/runs')
  expect(options.method).toBe('POST')
  expect([...new Set(form.keys())]).toEqual(['files'])
  expect(form.getAll('files').map((file) => (file as File).name)).toEqual(['vero.pdf', 'elake.pdf'])
})

test('a rejected upload throws the message from the backend', async () => {
  fakeBackend(413, { detail: 'Tiedosto on liian suuri.' })

  await expect(createRun(files))
    .rejects.toThrow('Tiedosto on liian suuri.')
})

test('refused files throw a refusal, and other rejections do not', async () => {
  fakeBackend(422, { detail: 'a.pdf: väärä asiakirja' })
  await expect(createRun(files)).rejects.toThrow('a.pdf: väärä asiakirja')
  await expect(createRun(files)).rejects.toBeInstanceOf(UploadRefused)

  fakeBackend(503, { detail: 'Asiakirjoja ei voitu tunnistaa.' })
  await expect(createRun(files)).rejects.not.toBeInstanceOf(UploadRefused)
})

test('a validation error list is replaced with a general message', async () => {
  fakeBackend(422, { detail: [{ msg: 'Field required' }] })

  await expect(createRun(files)).rejects.toThrow(START_FAILED)
})

test('an error without a JSON body gets a general message', async () => {
  vi.stubGlobal('fetch', async () => new Response('', { status: 502 }))

  await expect(createRun(files)).rejects.toThrow(START_FAILED)
})

test('an unreachable server is reported as a lost connection', async () => {
  vi.stubGlobal('fetch', async () => {
    throw new TypeError('Failed to fetch')
  })

  await expect(createRun(files)).rejects.toThrow(CONNECTION_LOST)
})

test('nothing is opened if the check is stopped before the run exists', async () => {
  fakeBackend()
  const run = Promise.resolve('run-1')

  startCheck(run, vi.fn(), vi.fn(), vi.fn())()
  await run

  expect(FakeEventSource.opened).toHaveLength(0)
})
