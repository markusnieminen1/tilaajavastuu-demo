import type { ReactNode } from 'react'
import { Box, Group, Text } from '@mantine/core'
import classes from './marks.module.css'
import { StatusMark } from './StatusMark'

type FileRowProps = {
  name: string
  problem?: string
  action?: ReactNode
}

export function FileRow({ name, problem, action }: FileRowProps) {
  return (
    <Box className={`${classes.row} ${classes.file}`} mod={{ status: problem ? 'failed' : undefined }} p="xs">
      <Group gap="sm" wrap="nowrap" align="flex-start">
        <StatusMark status={problem ? 'failed' : undefined} />
        <Box flex={1} miw={0} style={{ overflowWrap: 'anywhere' }}>
          <Text fw={problem ? 700 : 400}>{name}</Text>
          {problem && <Text c="red.9">{problem}</Text>}
        </Box>
        {action}
      </Group>
    </Box>
  )
}
