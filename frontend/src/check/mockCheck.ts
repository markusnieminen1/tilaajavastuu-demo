import type { CheckProgress, CheckResult } from './checkResult'

export const TICK_MS = 900
const STEPS_BEFORE_CHECKING = 2

// Stands in for the backend until it exists: the files are not read
export function startMockCheck(
  onProgress: (progress: CheckProgress) => void,
  onFinished: (result: CheckResult) => void,
) {
  let ticks = 0

  const timer = setInterval(() => {
    ticks += 1
    const checkedCount = Math.max(0, ticks - STEPS_BEFORE_CHECKING)

    if (checkedCount < mockResult.requirements.length) {
      onProgress({
        completedSteps: Math.min(ticks, STEPS_BEFORE_CHECKING),
        requirements: mockResult.requirements.slice(0, checkedCount),
      })
    } else {
      clearInterval(timer)
      onFinished(mockResult)
    }
  }, TICK_MS)

  return () => clearInterval(timer)
}

export const mockResult: CheckResult = {
  requirements: [
    {
      name: 'Tapaturmavakuutus',
      status: 'missing',
      reason: 'Todistusta ei löytynyt tiedostoista.',
      section: 'Laki 1233/2006, 5 a §',
      sourceFile: null,
    },
    {
      name: 'Verovelka',
      status: 'unclear',
      reason: 'Yrityksellä on verovelkaa ja maksujärjestely. Arvioi, riittääkö selvitys.',
      section: 'Laki 1233/2006, 5 § 1 mom. 3 kohta',
      sourceFile: 'verovelkatodistus.pdf',
    },
    {
      name: 'Eläkevakuutus',
      status: 'passed',
      reason: 'Vakuutus on voimassa ja maksut on maksettu.',
      section: 'Laki 1233/2006, 5 § 1 mom. 4 kohta',
      sourceFile: 'elakevakuutus.pdf',
    },
    {
      name: 'Kaupparekisteriote',
      status: 'passed',
      reason: 'Yritys on merkitty kaupparekisteriin.',
      section: 'Laki 1233/2006, 5 § 1 mom. 2 kohta',
      sourceFile: 'kaupparekisteriote.pdf',
    },
  ],
  extractedValues: [
    { file: 'kaupparekisteriote.pdf', field: 'Yritys', value: 'Esimerkki Infra Oy', requirement: 'Kaupparekisteriote' },
    { file: 'kaupparekisteriote.pdf', field: 'Y-tunnus', value: '1234567-8', requirement: 'Kaupparekisteriote' },
    { file: 'kaupparekisteriote.pdf', field: 'Rekisterin tila', value: 'Rekisterissä', requirement: 'Kaupparekisteriote' },
    { file: 'kaupparekisteriote.pdf', field: 'Otteen päiväys', value: '1.12.2026', requirement: 'Kaupparekisteriote' },
    { file: 'verovelkatodistus.pdf', field: 'Y-tunnus', value: '1234567-8', requirement: 'Verovelka' },
    { file: 'verovelkatodistus.pdf', field: 'Verovelka', value: '2 400,00 €', requirement: 'Verovelka' },
    { file: 'verovelkatodistus.pdf', field: 'Maksujärjestely', value: 'Kyllä', requirement: 'Verovelka' },
    { file: 'verovelkatodistus.pdf', field: 'Todistuksen päiväys', value: '3.12.2026', requirement: 'Verovelka' },
    { file: 'elakevakuutus.pdf', field: 'Y-tunnus', value: '1234567-8', requirement: 'Eläkevakuutus' },
    { file: 'elakevakuutus.pdf', field: 'Vakuutus voimassa', value: 'Kyllä', requirement: 'Eläkevakuutus' },
    { file: 'elakevakuutus.pdf', field: 'Maksamattomat maksut', value: '0,00 €', requirement: 'Eläkevakuutus' },
    { file: 'elakevakuutus.pdf', field: 'Todistuksen päiväys', value: '2.12.2026', requirement: 'Eläkevakuutus' },
  ],
}
