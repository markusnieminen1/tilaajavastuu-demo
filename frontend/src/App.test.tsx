import { StrictMode } from 'react'
import { MantineProvider } from '@mantine/core'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import { App } from './App'
import { fakeBackend, FakeEventSource } from './check/testBackend'

const user = userEvent.setup()

async function checkFile() {
  render(<StrictMode><App /></StrictMode>, { wrapper: MantineProvider })
  const input = document.querySelector<HTMLInputElement>('input[type="file"]')!
  await user.upload(input, new File(['content'], 'vero.pdf', { type: 'application/pdf' }))
  await screen.findByText('vero.pdf')
  await user.click(screen.getByRole('button', { name: 'Tarkista asiakirjat' }))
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

test('the chosen files are kept after a refusal', async () => {
  fakeBackend(422, { detail: 'vero.pdf: väärä asiakirja' })
  await checkFile()

  await user.click(await screen.findByRole('button', { name: 'Muuta tiedostoja' }))
  screen.getByRole('button', { name: 'Poista vero.pdf' })
})

test('the chosen files are cleared after another error', async () => {
  fakeBackend(503, { detail: 'Asiakirjoja ei voitu tunnistaa.' })
  await checkFile()

  await user.click(await screen.findByRole('button', { name: 'Palaa alkuun' }))
  expect(screen.queryByText('vero.pdf')).toBeNull()
})
