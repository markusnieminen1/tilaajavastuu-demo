import { useState } from 'react'
import { Checkbox, Container, Grid, Radio, Stack, Text, Title } from '@mantine/core'
import { getUploadState, type ContractType } from '../lib/applicability'

const limitLabels: Record<ContractType, string> = {
  subcontract: 'Sopimuksen arvo on alle 9 000 € (alv 0 %)',
  agency: 'Työ kestää enintään 10 työpäivää',
}

export function LandingPage() {
  const [contractType, setContractType] = useState<ContractType | null>(null)
  const [isBelowLimit, setIsBelowLimit] = useState(false)
  const uploadState = getUploadState(contractType, isBelowLimit)

  function changeContractType(type: ContractType) {
    setContractType(type)
    setIsBelowLimit(false)
  }

  return (
    <Container size="md" py="xl">
      <Title order={1} mb="xl">Tilaajavastuu-demo</Title>
      <Grid gap="xl">
        <Grid.Col span={{ base: 12, sm: 6 }}>
          <Stack>
            <Radio.Group
              label="Sopimustyyppi"
              value={contractType}
              onChange={(value) => changeContractType(value as ContractType)}
            >
              <Stack mt="xs">
                <Radio value="subcontract" label="Alihankinta" />
                <Radio value="agency" label="Vuokratyö" />
              </Stack>
            </Radio.Group>
            {contractType && (
              <Checkbox
                label={limitLabels[contractType]}
                checked={isBelowLimit}
                onChange={(event) => setIsBelowLimit(event.currentTarget.checked)}
              />
            )}
            {uploadState === 'notCovered' && (
              <Text>Tilaajavastuulaki ei koske tätä sopimusta</Text>
            )}
          </Stack>
        </Grid.Col>
        <Grid.Col span={{ base: 12, sm: 6 }}>{/* upload, next */}</Grid.Col>
      </Grid>
    </Container>
  )
}
