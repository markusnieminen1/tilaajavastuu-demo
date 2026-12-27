import { useEffect, useState } from 'react'
import { Box, Button, Text, Title } from '@mantine/core'
import {
  getVerdict, stepTitles, type CheckProgress, type CheckResult, type Verdict,
} from './checkResult'
import classes from './CheckView.module.css'
import { ExtractedValues } from './ExtractedValues'
import { startMockCheck } from './mockCheck'
import { RequirementList } from './RequirementList'
import { StepProgress } from './StepProgress'

const verdictTitles: Record<Verdict, string> = {
  incomplete: 'Puutteita',
  unclear: 'Tarkista käsin',
  passed: 'Kunnossa',
}

type CheckViewProps = {
  onReturn: () => void
}

export function CheckView({ onReturn }: CheckViewProps) {
  const [progress, setProgress] = useState<CheckProgress>({ completedSteps: 0, requirements: [] })
  const [result, setResult] = useState<CheckResult | null>(null)
  const title = result
    ? verdictTitles[getVerdict(result.requirements)]
    : stepTitles[progress.completedSteps]

  useEffect(() => startMockCheck(setProgress, setResult), [])

  return (
    <Box py="xl">
      <Title order={2} aria-live="polite">
        <span key={title} className={classes.fadeIn}>{title}</span>
      </Title>
      <Box mih={25} mt="xs" mb="lg">
        {result
          ? <Text className={classes.fadeIn} c="gray.7">Esimerkkitulos. Lataamiasi tiedostoja ei ole luettu.</Text>
          : <StepProgress completedSteps={progress.completedSteps} />}
      </Box>
      <RequirementList requirements={result?.requirements ?? progress.requirements} />
      {result && (
        <Box className={classes.fadeIn}>
          <ExtractedValues values={result.extractedValues} />
          <Button mt="xl" onClick={onReturn}>Palaa alkuun</Button>
        </Box>
      )}
    </Box>
  )
}
