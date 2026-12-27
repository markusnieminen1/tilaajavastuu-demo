import { expect, test } from 'vitest'
import { getVerdict, sortProblemsFirst, type Requirement, type RequirementStatus } from './checkResult'

function requirement(status: RequirementStatus): Requirement {
  return { name: status, status, reason: '', section: '', sourceFile: null }
}

test('passed when every requirement has passed', () => {
  expect(getVerdict([requirement('passed'), requirement('passed')])).toBe('passed')
})

test('unclear when a requirement needs a person', () => {
  expect(getVerdict([requirement('passed'), requirement('unclear')])).toBe('unclear')
})

test('incomplete when a requirement has failed or is missing, even if another is unclear', () => {
  expect(getVerdict([requirement('unclear'), requirement('failed')])).toBe('incomplete')
  expect(getVerdict([requirement('unclear'), requirement('missing')])).toBe('incomplete')
})

test('problems come before passed requirements', () => {
  const requirements = [
    requirement('passed'), requirement('unclear'), requirement('missing'), requirement('failed'),
  ]
  expect(sortProblemsFirst(requirements).map(({ status }) => status))
    .toEqual(['failed', 'missing', 'unclear', 'passed'])
})
