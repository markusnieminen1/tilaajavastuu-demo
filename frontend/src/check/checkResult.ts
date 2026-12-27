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

export type CheckResult = {
  requirements: Requirement[]
  extractedValues: ExtractedValue[]
}

const statusOrder: RequirementStatus[] = ['failed', 'missing', 'unclear', 'passed']

export function getVerdict(requirements: Requirement[]): Verdict {
  const statuses = requirements.map((requirement) => requirement.status)

  if (statuses.includes('failed') || statuses.includes('missing')) return 'incomplete'
  if (statuses.includes('unclear')) return 'unclear'
  return 'passed'
}

export function sortProblemsFirst(requirements: Requirement[]): Requirement[] {
  return requirements.toSorted(
    (a, b) => statusOrder.indexOf(a.status) - statusOrder.indexOf(b.status),
  )
}
