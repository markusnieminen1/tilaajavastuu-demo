import { Box } from '@mantine/core'
import type { RequirementStatus } from './check/checkResult'
import { statuses } from './statuses'

// Without a status it keeps the column, so names stay aligned
export function StatusMark({ status }: { status?: RequirementStatus }) {
  const mark = status && statuses[status]

  return (
    <Box w={20} h={20} flex="none" c={status === 'passed' ? 'black' : mark?.color}>
      {mark && <mark.Icon size={20} stroke={3} aria-hidden />}
    </Box>
  )
}
