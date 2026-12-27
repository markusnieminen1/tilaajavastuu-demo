import { Box, Button, Text, Title } from '@mantine/core'
import { getVerdict, type CheckResult, type Verdict } from '../check/checkResult'
import { ExtractedValues } from './ExtractedValues'
import { RequirementList } from './RequirementList'

const verdictTitles: Record<Verdict, string> = {
  incomplete: 'Puutteita',
  unclear: 'Tarkista käsin',
  passed: 'Kunnossa',
}

type ResultsViewProps = {
  result: CheckResult
  onReturn: () => void
}

export function ResultsView({ result, onReturn }: ResultsViewProps) {
  return (
    <Box py="xl">
      <Title order={2}>{verdictTitles[getVerdict(result.requirements)]}</Title>
      <Text c="gray.7" mb="lg">Esimerkkitulos. Lataamiasi tiedostoja ei ole luettu.</Text>
      <RequirementList requirements={result.requirements} />
      <ExtractedValues values={result.extractedValues} />
      <Button mt="xl" onClick={onReturn}>Palaa alkuun</Button>
    </Box>
  )
}
