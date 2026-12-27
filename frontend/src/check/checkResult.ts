export type RequirementStatus = 'failed' | 'not_checked' | 'unclear' | 'passed'
export type Verdict = 'incomplete' | 'unclear' | 'passed' | 'not_checked'

export type RequirementCheck = {
  label: string
  status: RequirementStatus
  explanation: string
  section: string | null
}

export type Requirement = {
  name: string
  status: RequirementStatus
  reason: string
  section: string
  sourceFile: string | null
  checks: RequirementCheck[]
}

export type ExtractedValue = {
  file: string
  field: string
  value: string
  requirement: string
}

export type RejectedFile = {
  file: string
  reason: string
}

export type TokenUsage = {
  calls: number
  inputTokens: number
  outputTokens: number
  // null when a model has no known price
  costUsd: number | null
}

export type Usage = {
  models: (TokenUsage & { model: string })[]
  total: TokenUsage
}

export type CheckProgress = {
  completedSteps: number
  requirements: Requirement[]
}

export type CheckResult = {
  verdict: Verdict
  requirements: Requirement[]
  rejectedFiles: RejectedFile[]
  warnings: string[]
  extractedValues: ExtractedValue[]
  usage?: Usage
}

export const stepTitles = ['Luetaan asiakirjoja', 'Poimitaan tiedot', 'Tarkistetaan vaatimukset']

// In the order they are shown and checked
export const requirementNames = [
  'Tapaturmavakuutus',
  'Verovelka',
  'Eläkevakuutus',
  'Kaupparekisteriote',
]
