import { useEffect, useState } from 'react'
import { Box, Button, Stack, Text, Title } from '@mantine/core'
import { stepTitles, type CheckProgress, type CheckResult, type Verdict } from './checkResult'
import classes from './CheckView.module.css'
import { ExtractedValues } from './ExtractedValues'
import { RejectedFiles } from './RejectedFiles'
import { RequirementList } from './RequirementList'
import { startCheck, UploadRefused } from './runCheck'
import { StepProgress } from './StepProgress'

const verdictTitles: Record<Verdict, string> = {
  incomplete: 'Puutteita',
  unclear: 'Tarkista käsin',
  passed: 'Kunnossa',
}

type CheckViewProps = {
  run: Promise<string>
  onReturn: () => void
  onChangeFiles: () => void
}

export function CheckView({ run, onReturn, onChangeFiles }: CheckViewProps) {
  const [progress, setProgress] = useState<CheckProgress>({ completedSteps: 0, requirements: [] })
  const [result, setResult] = useState<CheckResult | null>(null)
  const [error, setError] = useState<Error | null>(null)

  useEffect(() => startCheck(run, setProgress, setResult, setError), [run])

  if (error instanceof UploadRefused) {
    return (
      <Box py="xl">
        <Title order={2} aria-live="polite">Tiedostoja ei hyväksytty</Title>
        <Stack role="alert" gap="xs" mt="xs">
          {error.message.split('\n').map((line) => <Text key={line}>{line}</Text>)}
        </Stack>
        <Button mt="xl" onClick={onChangeFiles}>Muuta tiedostoja</Button>
      </Box>
    )
  }

  if (error) {
    return (
      <Box py="xl">
        <Title order={2} aria-live="polite">Tarkistus epäonnistui</Title>
        <Text role="alert" mt="xs">{error.message}</Text>
        <Button mt="xl" onClick={onReturn}>Palaa alkuun</Button>
      </Box>
    )
  }

  const title = result ? verdictTitles[result.verdict] : stepTitles[progress.completedSteps]

  return (
    <Box py="xl">
      <Title order={2} aria-live="polite">
        <span key={title} className={classes.fadeIn}>{title}</span>
      </Title>
      <Box mih={25} mt="xs" mb="lg">
        {result
          ? (
            <Text className={classes.fadeIn} c="gray.7">
              Vain neljä vaatimusta tarkistetaan. Asiakirjojen aitoutta ei varmisteta.
            </Text>
          )
          : <StepProgress completedSteps={progress.completedSteps} />}
      </Box>
      <RequirementList requirements={result?.requirements ?? progress.requirements} />
      {result && (
        <Box className={classes.fadeIn}>
          {result.rejectedFiles.length > 0 && <RejectedFiles files={result.rejectedFiles} />}
          <ExtractedValues values={result.extractedValues} />
          <Button mt="xl" onClick={onReturn}>Palaa alkuun</Button>
        </Box>
      )}
    </Box>
  )
}
