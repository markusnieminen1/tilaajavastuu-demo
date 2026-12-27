import { expect, test } from 'vitest'
import { getUploadState } from './applicability'

test('disabled until a contract type is chosen', () => {
  expect(getUploadState(null, false)).toBe('disabled')
})

test('Enabled for subcontract', () => {
  expect(getUploadState("subcontract", false)).toBe('enabled')
})

test('enabled for agency work', () => {
  expect(getUploadState('agency', false)).toBe('enabled')
})

test('not covered for a subcontract below the limit', () => {
  expect(getUploadState('subcontract', true)).toBe('notCovered')
})

test('not covered for agency work below the limit', () => {
  expect(getUploadState('agency', true)).toBe('notCovered')
})

test('disabled without a contract type even if the limit is ticked', () => {
  expect(getUploadState(null, true)).toBe('disabled')
})
