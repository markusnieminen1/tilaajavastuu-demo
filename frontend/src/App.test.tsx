import { StrictMode } from 'react'
import { MantineProvider } from '@mantine/core'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import { App } from './App'
import { fakeBackend, FakeEventSource } from './check/testBackend'

test('one click creates one run and one open connection in StrictMode', async () => {
  const fetch = fakeBackend()
  const user = userEvent.setup()
  render(<StrictMode><App /></StrictMode>, { wrapper: MantineProvider })

  await user.click(screen.getByLabelText('Alihankinta'))
  const input = document.querySelector<HTMLInputElement>('input[type="file"]')!
  await user.upload(input, new File(['content'], 'vero.pdf', { type: 'application/pdf' }))
  await screen.findByText('vero.pdf')
  await user.click(screen.getByRole('button', { name: 'Tarkista asiakirjat' }))

  await vi.waitFor(() => expect(FakeEventSource.opened).not.toHaveLength(0))
  expect(fetch).toHaveBeenCalledTimes(1)
  expect(FakeEventSource.opened.filter((source) => !source.isClosed)).toHaveLength(1)
})
