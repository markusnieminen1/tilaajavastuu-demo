import { MantineProvider } from '@mantine/core'
import { act, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import type { CheckResult, Requirement, RequirementStatus, Verdict } from './checkResult'
import { CheckView } from './CheckView'
import { fakeBackend, FakeEventSource, loseConnection, sendEvent } from './testBackend'

const result: CheckResult = {
  verdict: 'incomplete',
  requirements: [
    {
      name: 'Tapaturmavakuutus',
      status: 'not_checked',
      reason: 'Todistusta ei löytynyt.',
      section: 'Laki 1233/2006, 5 a §',
      sourceFile: null,
      checks: [
        {
          label: 'Todistus',
          status: 'not_checked',
          explanation: 'Todistusta ei löytynyt.',
          section: 'Laki 1233/2006, 5 a §',
        },
      ],
    },
    {
      name: 'Verovelka',
      status: 'unclear',
      reason: 'Yrityksellä on maksujärjestely.',
      section: 'Laki 1233/2006, 5 § 1 mom. 3 kohta',
      sourceFile: 'vero.pdf',
      checks: [
        {
          label: 'Todistus on enintään 3 kuukautta vanha',
          status: 'passed',
          explanation: 'Todistus on päivätty 1.12.2026.',
          section: 'Laki 1233/2006, 7 §',
        },
        {
          label: 'Y-tunnus on sama kaikissa asiakirjoissa',
          status: 'unclear',
          explanation: 'Y-tunnusta ei voitu lukea.',
          section: null,
        },
      ],
    },
    {
      name: 'Eläkevakuutus',
      status: 'passed',
      reason: 'Maksut on maksettu.',
      section: 'Laki 1233/2006, 5 § 1 mom. 4 kohta',
      sourceFile: 'elake.pdf',
      checks: [
        {
          label: 'Todistus löytyi',
          status: 'passed',
          explanation: 'Todistus on tiedostossa elake.pdf.',
          section: 'Laki 1233/2006, 5 § 1 mom. 4 kohta',
        },
      ],
    },
    {
      name: 'Kaupparekisteriote',
      status: 'failed',
      reason: 'Ote on liian vanha.',
      section: 'Laki 1233/2006, 5 § 1 mom. 2 kohta',
      sourceFile: 'ote.pdf',
      checks: [],
    },
  ],
  rejectedFiles: [],
  warnings: [],
  extractedValues: [
    { file: 'vero.pdf', field: 'Verovelka', value: '2 400,00 €', requirement: 'Verovelka' },
    { file: 'vero.pdf', field: 'Maksujärjestely', value: 'Kyllä', requirement: 'Verovelka' },
  ],
}

const onReturn = vi.fn()
let unmount: () => void

async function renderView(run = Promise.resolve('run-1')) {
  await act(async () => {
    unmount = render(<CheckView run={run} onReturn={onReturn} />, { wrapper: MantineProvider }).unmount
  })
}

beforeEach(() => {
  fakeBackend()
})

afterEach(() => {
  onReturn.mockClear()
})

function title() {
  return screen.getByRole('heading', { level: 2 }).textContent
}

function completedSteps() {
  return screen.getByRole('progressbar').getAttribute('aria-valuenow')
}

function rows() {
  return screen.getAllByRole('heading', { level: 3 }).map((row) => row.textContent)
}

function returnToStart() {
  fireEvent.click(screen.getByRole('button', { name: 'Palaa alkuun' }))
  expect(onReturn).toHaveBeenCalled()
}

test('the events of the run are followed', async () => {
  await renderView()
  expect(FakeEventSource.opened.map((source) => source.url)).toEqual(['/api/v1/runs/run-1/events'])
})

test('step events move the title and the progress', async () => {
  await renderView()
  expect(title()).toBe('Luetaan asiakirjoja')
  expect(completedSteps()).toBe('0')

  sendEvent('step', { completedSteps: 1 })
  expect(title()).toBe('Poimitaan tiedot')
  expect(completedSteps()).toBe('1')

  sendEvent('step', { completedSteps: 2 })
  expect(title()).toBe('Tarkistetaan vaatimukset')
  expect(completedSteps()).toBe('2')
})

test('requirement events fill the rows one by one', async () => {
  await renderView()
  expect(rows()).toEqual(['Tapaturmavakuutus', 'Verovelka', 'Eläkevakuutus', 'Kaupparekisteriote'])

  sendEvent('requirement', result.requirements[0])
  expect(rows()).toEqual(['TapaturmavakuutusEi tarkistettu', 'Verovelka', 'Eläkevakuutus', 'Kaupparekisteriote'])

  sendEvent('requirement', result.requirements[1])
  expect(rows()).toEqual(['TapaturmavakuutusEi tarkistettu', 'VerovelkaTarkista käsin', 'Eläkevakuutus', 'Kaupparekisteriote'])
})

test('a requirement opens only after it has been checked', async () => {
  await renderView()
  const row = screen.getByRole<HTMLButtonElement>('button', { name: /^Verovelka/ })
  expect(row.disabled).toBe(true)

  sendEvent('requirement', result.requirements[1])
  expect(row.disabled).toBe(false)
  fireEvent.click(row)
  const panel = within(await screen.findByRole('region', { name: /^Verovelka/ }))
  panel.getByText('Yrityksellä on maksujärjestely.')
})

async function openRow(requirement: Requirement) {
  await renderView()
  sendEvent('requirement', requirement)
  const name = new RegExp(`^${requirement.name}`)
  fireEvent.click(screen.getByRole('button', { name }))
  return screen.findByRole('region', { name })
}

test('an unchecked row shows its reason and section only once, in the check', async () => {
  const panel = await openRow(result.requirements[0])
  expect(panel.textContent).toBe('TodistusEi tarkistettuTodistusta ei löytynyt.Laki 1233/2006, 5 a §')
})

test('a passed row shows only its checks', async () => {
  const panel = await openRow(result.requirements[2])
  expect(panel.textContent).toBe(
    'Todistus löytyiKunnossaTodistus on tiedostossa elake.pdf.Laki 1233/2006, 5 § 1 mom. 4 kohta',
  )
})

test('an unclear row starts with its reason when no check says the same', async () => {
  const panel = await openRow(result.requirements[1])
  expect(panel.textContent).toMatch(/^Yrityksellä on maksujärjestely\.Todistus on enintään/)
  expect(panel.textContent).not.toContain('vero.pdf')
  expect(panel.textContent).not.toContain('5 § 1 mom. 3 kohta')
})

test('an opened requirement lists every check with its status, explanation and section', async () => {
  await renderView()
  sendEvent('requirement', result.requirements[1])
  fireEvent.click(screen.getByRole('button', { name: /^Verovelka/ }))

  const panel = within(await screen.findByRole('region', { name: /^Verovelka/ }))
  expect(panel.getAllByRole('listitem').map((check) => check.textContent)).toEqual([
    'Todistus on enintään 3 kuukautta vanhaKunnossaTodistus on päivätty 1.12.2026.Laki 1233/2006, 7 §',
    'Y-tunnus on sama kaikissa asiakirjoissaTarkista käsinY-tunnusta ei voitu lukea.',
  ])
})

function withStatuses(...statuses: RequirementStatus[]) {
  return result.requirements.map((requirement, index) => ({ ...requirement, status: statuses[index] }))
}

test.each<[Verdict, string, RequirementStatus[]]>([
  ['passed', 'Tarkistetut kunnossa', ['not_checked', 'passed', 'not_checked', 'not_checked']],
  ['passed', 'Tarkistetut kunnossa', ['passed', 'passed', 'passed', 'not_checked']],
  ['unclear', 'Tarkista käsin', ['not_checked', 'unclear', 'not_checked', 'not_checked']],
  ['incomplete', 'Puutteita', ['failed', 'passed', 'not_checked', 'not_checked']],
  ['not_checked', 'Mitään ei tarkistettu', ['not_checked', 'not_checked', 'not_checked', 'not_checked']],
])('a partial %s result is titled %s and counted', async (verdict, expected, statuses) => {
  await renderView()
  sendEvent('finished', { ...result, verdict, requirements: withStatuses(...statuses) })

  expect(title()).toBe(expected)
  const checked = statuses.filter((status) => status !== 'not_checked').length
  screen.getByText(`${checked}/4 vaatimusta tarkistettu`)
  expect(screen.queryByText('Puuttuu')).toBeNull()
})

test.each([
  ['incomplete', 'Puutteita'],
  ['unclear', 'Tarkista käsin'],
  ['passed', 'Kunnossa'],
])('the finished event shows the %s verdict of the backend', async (verdict, expected) => {
  await renderView()
  const requirements = withStatuses('failed', 'unclear', 'passed', 'passed')
  sendEvent('finished', { ...result, verdict, requirements })

  expect(title()).toBe(expected)
  expect(screen.queryByText(/vaatimusta tarkistettu/)).toBeNull()
  expect(screen.queryByRole('progressbar')).toBeNull()
  screen.getByText(/Vain neljä vaatimusta tarkistetaan\. Asiakirjojen aitoutta ei varmisteta\./)
  expect(FakeEventSource.opened[0].isClosed).toBe(true)
  returnToStart()
})

test('the model usage is shown last, only with a finished result', async () => {
  await renderView()
  expect(screen.queryByText(/listahintojen/)).toBeNull()

  const used = { calls: 8, inputTokens: 100, outputTokens: 20, costUsd: 0.5 }
  sendEvent('finished', { ...result, usage: { models: [{ model: 'm', ...used }], total: used } })

  const button = screen.getByRole('button', { name: 'Palaa alkuun' })
  const note = screen.getByText(/listahintojen/)
  expect(button.compareDocumentPosition(note)).toBe(Node.DOCUMENT_POSITION_FOLLOWING)
})

test('rejected files are listed with their reason', async () => {
  await renderView()
  sendEvent('finished', {
    ...result,
    rejectedFiles: [{ file: 'muistio.pdf', reason: 'Asiakirjaa ei tunnistettu.' }],
  })

  screen.getByRole('heading', { name: 'Hylätyt tiedostot' })
  screen.getByText('muistio.pdf')
  screen.getByText('Asiakirjaa ei tunnistettu.')
})

test('the list of rejected files is hidden when there are none', async () => {
  await renderView()
  sendEvent('finished', result)

  expect(screen.queryByText('Hylätyt tiedostot')).toBeNull()
})

test('the extracted values open as a table with the source file of each value', async () => {
  await renderView()
  sendEvent('finished', result)
  expect(screen.queryByRole('table')).toBeNull()

  fireEvent.click(screen.getByRole('button', { name: /poimitut tiedot/ }))
  await screen.findByRole('table')
  expect(screen.getAllByRole('row')).toHaveLength(result.extractedValues.length + 1)
  screen.getByRole('row', { name: 'Verovelka 2 400,00 € vero.pdf Verovelka' })
})

function expectErrorWithoutVerdict(message: string) {
  expect(title()).toBe('Tarkistus epäonnistui')
  screen.getByText(message)
  expect(screen.queryByText(/Puutteita|Kunnossa|Tarkista käsin|Ei tarkistettu/)).toBeNull()
  expect(screen.queryByRole('progressbar')).toBeNull()
  returnToStart()
}

test('a rejected upload shows the message and opens no connection', async () => {
  const run = Promise.reject(new Error('Tiedosto ei ole PDF.'))
  await renderView(run)

  expectErrorWithoutVerdict('Tiedosto ei ole PDF.')
  expect(FakeEventSource.opened).toHaveLength(0)
})

test('a failed run shows its message and no verdict', async () => {
  await renderView()
  sendEvent('requirement', result.requirements[0])
  sendEvent('failed', { message: 'Tietojen poiminta epäonnistui.' })

  expectErrorWithoutVerdict('Tietojen poiminta epäonnistui.')
  expect(FakeEventSource.opened[0].isClosed).toBe(true)
})

test('a lost connection closes it and shows a message', async () => {
  await renderView()
  sendEvent('requirement', result.requirements[0])
  loseConnection()

  expectErrorWithoutVerdict('Yhteys palvelimeen katkesi.')
  expect(FakeEventSource.opened[0].isClosed).toBe(true)
})

test('the connection is closed when the view is left', async () => {
  await renderView()
  expect(FakeEventSource.opened[0].isClosed).toBe(false)

  act(() => unmount())
  expect(FakeEventSource.opened[0].isClosed).toBe(true)
})

test.each<[RequirementStatus, string]>([
  ['passed', 'Kunnossa'],
  ['failed', 'Ei kunnossa'],
  ['unclear', 'Tarkista käsin'],
  ['not_checked', 'Ei tarkistettu'],
])('a %s row carries its status and shows it in words', async (status, word) => {
  await renderView()
  sendEvent('requirement', { ...result.requirements[2], status })

  const row = screen.getByRole('button', { name: /^Eläkevakuutus/ })
  expect(row.textContent).toBe(`Eläkevakuutus${word}`)
  expect(row.closest('[data-status]')?.getAttribute('data-status')).toBe(status)
})

test('a rejected file is marked', async () => {
  await renderView()
  sendEvent('finished', {
    ...result,
    rejectedFiles: [{ file: 'muistio.pdf', reason: 'Asiakirjaa ei tunnistettu.' }],
  })

  expect(screen.getByText('muistio.pdf').closest('[data-status="failed"]')).not.toBeNull()
})

test('a warning is shown with the result', async () => {
  await renderView()
  sendEvent('finished', { ...result, warnings: ['Yrityksen nimi ei ole sama.'] })

  expect(screen.getByText('Yrityksen nimi ei ole sama.')).toBeTruthy()
})

test('questions can be asked only after the check has finished', async () => {
  await renderView()
  sendEvent('requirement', result.requirements[0])
  expect(screen.queryByRole('textbox', { name: 'Kysymys' })).toBeNull()

  sendEvent('finished', result)
  screen.getByRole('textbox', { name: 'Kysymys' })
})
