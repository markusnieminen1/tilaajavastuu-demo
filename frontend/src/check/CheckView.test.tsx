import { MantineProvider } from '@mantine/core'
import { act, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { CheckView } from './CheckView'
import { mockResult, TICK_MS } from './mockCheck'

const onReturn = vi.fn()

beforeEach(() => {
  vi.useFakeTimers()
  render(<CheckView onReturn={onReturn} />, { wrapper: MantineProvider })
})

afterEach(() => {
  vi.useRealTimers()
})

function advance(ticks: number) {
  for (let tick = 0; tick < ticks; tick++) {
    act(() => vi.advanceTimersByTime(TICK_MS))
  }
}

function finishCheck() {
  advance(2 + mockResult.requirements.length)
}

function title() {
  return screen.getByRole('heading', { level: 2 }).textContent
}

function completedSteps() {
  return screen.getByRole('progressbar').getAttribute('aria-valuenow')
}

function rows() {
  return screen.getAllByRole('heading', { level: 3 }).map((row) => row.textContent)
}

test('the title and progress follow the steps and end in the verdict', () => {
  expect(title()).toBe('Luetaan asiakirjoja')
  expect(completedSteps()).toBe('0')

  advance(1)
  expect(title()).toBe('Poimitaan tiedot')
  expect(completedSteps()).toBe('1')

  advance(1)
  expect(title()).toBe('Tarkistetaan vaatimukset')
  expect(completedSteps()).toBe('2')

  advance(mockResult.requirements.length)
  expect(title()).toBe('Puutteita')
  expect(screen.queryByRole('progressbar')).toBeNull()
})

test('statuses fill in one by one and the rows keep their order', () => {
  expect(rows()).toEqual(['Tapaturmavakuutus', 'Verovelka', 'Eläkevakuutus', 'Kaupparekisteriote'])

  advance(3)
  expect(rows()).toEqual(['TapaturmavakuutusPuuttuu', 'Verovelka', 'Eläkevakuutus', 'Kaupparekisteriote'])

  advance(3)
  expect(rows()).toEqual([
    'TapaturmavakuutusPuuttuu',
    'VerovelkaTarkista käsin',
    'EläkevakuutusKunnossa',
    'KaupparekisterioteKunnossa',
    'Asiakirjoista poimitut tiedot (12)',
  ])
})

test('a requirement opens only after it has been checked', () => {
  const row = screen.getByRole<HTMLButtonElement>('button', { name: /^Verovelka/ })
  expect(row.disabled).toBe(true)

  finishCheck()
  expect(row.disabled).toBe(false)
  fireEvent.click(row)
  advance(1)
  const panel = within(screen.getByRole('region', { name: /^Verovelka/ }))
  panel.getByText(/maksujärjestely/)
  panel.getByText('Laki 1233/2006, 5 § 1 mom. 3 kohta')
  panel.getByText('Lähde: verovelkatodistus.pdf')
})

test('the extracted values open as a table with the source file of each value', () => {
  finishCheck()
  expect(screen.queryByRole('table')).toBeNull()

  fireEvent.click(screen.getByRole('button', { name: /poimitut tiedot/ }))
  advance(1)
  expect(screen.getAllByRole('row')).toHaveLength(mockResult.extractedValues.length + 1)
  screen.getByRole('row', { name: 'Verovelka 2 400,00 € verovelkatodistus.pdf Verovelka' })
})

test('the button returns to the start', () => {
  finishCheck()
  fireEvent.click(screen.getByRole('button', { name: 'Palaa alkuun' }))
  expect(onReturn).toHaveBeenCalled()
})
