import { useState } from 'react'
import { Box, Button, Checkbox, Divider, Flex, Radio, Stack, Text } from '@mantine/core'
import type { CheckRequest } from '../check/runCheck'
import { getUploadState, type ContractType } from '../lib/applicability'
import { FileUpload } from './FileUpload'

const limitLabels: Record<ContractType, string> = {
  subcontract: 'Sopimuksen arvo on alle 9 000 € (alv 0 %)',
  agency: 'Työ kestää enintään 10 työpäivää',
}

type LandingPageProps = {
  onCheck: (request: CheckRequest) => void
}

export function LandingPage({ onCheck }: LandingPageProps) {
  const [contractType, setContractType] = useState<ContractType | null>(null)
  const [isBelowLimit, setIsBelowLimit] = useState(false)
  const [files, setFiles] = useState<File[]>([])
  const uploadState = getUploadState(contractType, isBelowLimit)
  const isUploadDisabled = uploadState !== 'enabled'

  function changeContractType(type: ContractType) {
    setContractType(type)
    setIsBelowLimit(false)
    setFiles([])
  }

  return (
    <Flex direction={{ base: 'column', sm: 'row' }} columnGap="xl" mih={{ sm: 400 }}>
      <Box flex={1} miw={0} py="xl">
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
      </Box>
      <Divider orientation="vertical" visibleFrom="sm" />
      <Box flex={1} miw={0} py="xl">
        <FileUpload
          key={contractType}
          disabled={isUploadDisabled}
          files={files}
          onChange={setFiles}
        />
        <Button
          mt="md"
          disabled={isUploadDisabled || files.length === 0}
          onClick={() => contractType && onCheck({ contractType, files })}
        >
          Tarkista asiakirjat
        </Button>
      </Box>
    </Flex>
  )
}
