import { Box, Title } from '@mantine/core'
import { FileRow } from '../FileRow'
import type { RejectedFile } from './checkResult'

type RejectedFilesProps = {
  files: RejectedFile[]
}

export function RejectedFiles({ files }: RejectedFilesProps) {
  return (
    <Box mb="lg">
      <Title order={3} size="h4" mt="xl" mb="xs">Hylätyt tiedostot</Title>
      {files.map(({ file, reason }) => <FileRow key={file} name={file} problem={reason} />)}
    </Box>
  )
}
