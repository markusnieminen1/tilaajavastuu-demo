import { StrictMode } from 'react'
import { MantineProvider } from '@mantine/core'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import { App } from './App'
import { fakeBackend, FakeEventSource } from './check/testBackend'

const user = userEvent.setup()

function pdf(name: string) {
  return new File(['content'], name, { type: 'application/pdf' })
}

async function addFiles(...names: string[]) {
  const input = document.querySelector<HTMLInputElement>('input[type="file"]')!
  await user.upload(input, names.map(pdf))
  await screen.findByText(names[0])
}

function checkButton() {
  return screen.getByRole('button', { name: 'Tarkista asiakirjat' })
}

async function checkFiles(...names: string[]) {
  render(<StrictMode><App /></StrictMode>, { wrapper: MantineProvider })
  await addFiles(...names)
  await user.click(checkButton())
}

const checkFile = () => checkFiles('vero.pdf')

function refuse(...names: string[]) {
  const files = names.map((file) => ({ file, reason: `Syy: ${file}` }))
  return fakeBackend(422, { detail: 'hylätty', files })
}

async function checkRefusedFiles() {
  refuse('vero.pdf', 'lasku.pdf')
  await checkFiles('vero.pdf', 'lasku.pdf', 'elake.pdf')
  await screen.findByRole('alert')
}

test('one click creates one run and one open connection in StrictMode', async () => {
  const fetch = fakeBackend()
  await checkFile()

  await vi.waitFor(() => expect(FakeEventSource.opened).not.toHaveLength(0))
  expect(fetch).toHaveBeenCalledTimes(1)
  expect(FakeEventSource.opened.filter((source) => !source.isClosed)).toHaveLength(1)
})

test('the description is shown only on the landing page', async () => {
  fakeBackend(503, { detail: 'Asiakirjoja ei voitu tunnistaa.' })
  await checkFile()
  expect(screen.queryByText(/Demo tarkistaa alihankkijan/)).toBeNull()

  await user.click(await screen.findByRole('button', { name: 'Palaa alkuun' }))
  screen.getByText(/Demo tarkistaa alihankkijan/)
})

test('a refusal returns to the upload page with every file and marks the bad ones', async () => {
  await checkRefusedFiles()

  checkButton()
  expect(screen.queryByRole('heading', { level: 2 })).toBeNull()
  expect(screen.getAllByRole('button', { name: /^Poista/ })).toHaveLength(3)
  screen.getByText('Syy: vero.pdf')
  screen.getByText('Syy: lasku.pdf')
  expect(screen.queryByText('Syy: elake.pdf')).toBeNull()
})

test('only the rows of the bad files are marked, each with its reason', async () => {
  await checkRefusedFiles()

  const markedRows = [...document.querySelectorAll('[data-status="failed"]')]
  expect(markedRows.map((row) => row.textContent)).toEqual([
    'vero.pdfSyy: vero.pdfPoista',
    'lasku.pdfSyy: lasku.pdfPoista',
  ])
})

test('removing or replacing a bad file clears its mark', async () => {
  await checkRefusedFiles()

  await user.click(screen.getByRole('button', { name: 'Poista vero.pdf' }))
  expect(screen.queryByText('Syy: vero.pdf')).toBeNull()
  screen.getByText('Syy: lasku.pdf')

  await addFiles('lasku.pdf')
  await vi.waitFor(() => expect(screen.queryByText('Syy: lasku.pdf')).toBeNull())
  expect(screen.queryByRole('alert')).toBeNull()
})

test('the upload page is gone while the files are being sent, so they are sent once', async () => {
  const fetch = fakeBackend()
  vi.stubGlobal('fetch', fetch.mockImplementation(() => new Promise<Response>(() => {})))
  render(<App />, { wrapper: MantineProvider })
  await addFiles('vero.pdf')

  await user.dblClick(checkButton())

  expect(fetch).toHaveBeenCalledTimes(1)
  expect(screen.queryByRole('button', { name: 'Tarkista asiakirjat' })).toBeNull()
  screen.getByRole('progressbar')
})

test('the chosen files are cleared after another error', async () => {
  fakeBackend(503, { detail: 'Asiakirjoja ei voitu tunnistaa.' })
  await checkFile()

  await user.click(await screen.findByRole('button', { name: 'Palaa alkuun' }))
  expect(screen.queryByText('vero.pdf')).toBeNull()
})
