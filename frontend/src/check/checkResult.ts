export type RequirementStatus = 'failed' | 'missing' | 'unclear' | 'passed'
export type Verdict = 'incomplete' | 'unclear' | 'passed'

export type Requirement = {
  name: string
  status: RequirementStatus
  reason: string
  section: string
  sourceFile: string | null
}

export type ExtractedValue = {
  file: string
  field: string
  value: string
  requirement: string
}

export type CheckProgress = {
  completedSteps: number
  requirements: Requirement[]
}

export type CheckResult = {
  requirements: Requirement[]
  extractedValues: ExtractedValue[]
}

export const stepTitles = ['Luetaan asiakirjoja', 'Poimitaan tiedot', 'Tarkistetaan vaatimukset']

// In the order they are shown and checked
export const requirementNames = [
  'Tapaturmavakuutus',
  'Verovelka',
  'Eläkevakuutus',
  'Kaupparekisteriote',
]

export function getVerdict(requirements: Requirement[]): Verdict {
  const statuses = requirements.map((requirement) => requirement.status)

  if (statuses.includes('failed') || statuses.includes('missing')) return 'incomplete'
  if (statuses.includes('unclear')) return 'unclear'
  return 'passed'
}
