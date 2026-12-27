import { MantineProvider } from '@mantine/core'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test, vi } from 'vitest'
import { mockResult } from '../check/mockCheck'
import { ResultsView } from './ResultsView'

const onReturn = vi.fn()
const user = userEvent.setup()

beforeEach(() => {
  render(<ResultsView result={mockResult} onReturn={onReturn} />, { wrapper: MantineProvider })
})

test('shows the verdict and lists problems first', () => {
  expect(screen.getByRole('heading', { level: 2 }).textContent).toBe('Puutteita')
  expect(screen.getAllByRole('heading', { level: 3 }).map((row) => row.textContent)).toEqual([
    'TapaturmavakuutusPuuttuu',
    'VerovelkaTarkista käsin',
    'KaupparekisterioteKunnossa',
    'EläkevakuutusKunnossa',
    'Asiakirjoista poimitut tiedot (12)',
  ])
})

test('an opened requirement shows its reason, section and source file', async () => {
  await user.click(screen.getByRole('button', { name: /^Verovelka/ }))
  const panel = within(await screen.findByRole('region', { name: /^Verovelka/ }))
  panel.getByText(/maksujärjestely/)
  panel.getByText('Laki 1233/2006, 5 § 1 mom. 3 kohta')
  panel.getByText('Lähde: verovelkatodistus.pdf')
})

test('the extracted values open as a table with the source file of each value', async () => {
  expect(screen.queryByRole('table')).toBeNull()
  await user.click(screen.getByRole('button', { name: /poimitut tiedot/ }))
  await screen.findByRole('table')
  expect(screen.getAllByRole('row')).toHaveLength(mockResult.extractedValues.length + 1)
  screen.getByRole('row', { name: 'Verovelka 2 400,00 € verovelkatodistus.pdf Verovelka' })
})

test('the button returns to the start', async () => {
  await user.click(screen.getByRole('button', { name: 'Palaa alkuun' }))
  expect(onReturn).toHaveBeenCalled()
})
