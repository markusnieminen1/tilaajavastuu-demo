import { useEffect, useState } from 'react'
import { Box, Group, Progress, Text, Title } from '@mantine/core'
import type { CheckResult } from '../check/checkResult'
import { startMockCheck } from '../check/mockCheck'

const stepsAfterReading = ['Poimitaan tiedot', 'Tarkistetaan vaatimukset', 'Kirjoitetaan yhteenveto']

type ProcessingViewProps = {
  files: File[]
  onFinished: (result: CheckResult) => void
}

export function ProcessingView({ files, onFinished }: ProcessingViewProps) {
  const [completedSteps, setCompletedSteps] = useState(0)
  const stepCount = files.length + stepsAfterReading.length

  useEffect(
    () => startMockCheck(stepCount, setCompletedSteps, onFinished),
    [stepCount, onFinished],
  )

  function stepTitle() {
    if (completedSteps < files.length) {
      return `Luetaan asiakirjoja (${completedSteps + 1}/${files.length})`
    }
    return stepsAfterReading[completedSteps - files.length]
  }

  function fileStatus(index: number) {
    if (index < completedSteps) return 'Luettu'
    if (index === completedSteps) return 'Luetaan'
    return 'Odottaa'
  }

  return (
    <Box py="xl">
      <Title order={2} size="h3" mb="md" aria-live="polite">{stepTitle()}</Title>
      <Progress
        value={(completedSteps / stepCount) * 100}
        color="dark"
        size="sm"
        mb="lg"
        aria-label="Tarkistuksen eteneminen"
      />
      {files.map((file, index) => (
        <Group key={file.name} justify="space-between" wrap="nowrap" py="xs">
          <Text truncate>{file.name}</Text>
          <Text c="gray.7">{fileStatus(index)}</Text>
        </Group>
      ))}
    </Box>
  )
}
