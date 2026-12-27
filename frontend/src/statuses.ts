import { IconCheck, IconMinus, IconQuestionMark, IconX } from '@tabler/icons-react'
import type { RequirementStatus } from './check/checkResult'

// Each status differs by shape and word, so none depends on colour
export const statuses = {
  passed: { word: 'Kunnossa', Icon: IconCheck, color: 'gray.7', weight: 400 },
  failed: { word: 'Ei kunnossa', Icon: IconX, color: 'red.9', weight: 700 },
  unclear: { word: 'Tarkista käsin', Icon: IconQuestionMark, color: 'black', weight: 700 },
  not_checked: { word: 'Ei tarkistettu', Icon: IconMinus, color: 'gray.7', weight: 400 },
} satisfies Record<RequirementStatus, object>
