import { List, Text, Title } from '@mantine/core'
import type { RejectedFile } from './checkResult'

type RejectedFilesProps = {
  files: RejectedFile[]
}

export function RejectedFiles({ files }: RejectedFilesProps) {
  return (
    <>
      <Title order={3} size="h4" mt="xl" mb="xs">Hylätyt tiedostot</Title>
      <List listStyleType="none">
        {files.map(({ file, reason }) => (
          <List.Item key={file}>
            <Text>{file}</Text>
            <Text size="sm" c="gray.7">{reason}</Text>
          </List.Item>
        ))}
      </List>
    </>
  )
}
