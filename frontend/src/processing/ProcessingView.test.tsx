import { MantineProvider } from '@mantine/core'
import { act, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { mockResult, STEP_DURATION_MS } from '../check/mockCheck'
import { ProcessingView } from './ProcessingView'

const onFinished = vi.fn()
const files = [new File([''], 'vero.pdf'), new File([''], 'elake.pdf')]

beforeEach(() => {
  vi.useFakeTimers()
  onFinished.mockClear()
  render(<ProcessingView files={files} onFinished={onFinished} />, { wrapper: MantineProvider })
})

afterEach(() => {
  vi.useRealTimers()
})

function finishStep() {
  act(() => vi.advanceTimersByTime(STEP_DURATION_MS))
}

function title() {
  return screen.getByRole('heading').textContent
}

function progress() {
  return Number(screen.getByRole('progressbar').getAttribute('aria-valuenow'))
}

test('the title and bar follow the finished steps', () => {
  expect(title()).toBe('Luetaan asiakirjoja (1/2)')
  expect(progress()).toBe(0)

  finishStep()
  expect(title()).toBe('Luetaan asiakirjoja (2/2)')
  expect(progress()).toBe(20)

  finishStep()
  expect(title()).toBe('Poimitaan tiedot')

  finishStep()
  expect(title()).toBe('Tarkistetaan vaatimukset')

  finishStep()
  expect(title()).toBe('Kirjoitetaan yhteenveto')
  expect(progress()).toBe(80)
  expect(onFinished).not.toHaveBeenCalled()

  finishStep()
  expect(onFinished).toHaveBeenCalledWith(mockResult)
})

test('each file shows its own status', () => {
  expect(screen.getByText('vero.pdf').parentElement?.textContent).toBe('vero.pdfLuetaan')
  expect(screen.getByText('elake.pdf').parentElement?.textContent).toBe('elake.pdfOdottaa')

  finishStep()
  expect(screen.getByText('vero.pdf').parentElement?.textContent).toBe('vero.pdfLuettu')
  expect(screen.getByText('elake.pdf').parentElement?.textContent).toBe('elake.pdfLuetaan')
})
