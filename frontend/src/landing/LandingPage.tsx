import { useState } from 'react'
import { Box, Button } from '@mantine/core'
import { FileUpload } from './FileUpload'

type LandingPageProps = {
  onCheck: (files: File[]) => void
}

export function LandingPage({ onCheck }: LandingPageProps) {
  const [files, setFiles] = useState<File[]>([])

  return (
    <Box py="xl">
      <FileUpload files={files} onChange={setFiles} />
      <Button mt="md" disabled={files.length === 0} onClick={() => onCheck(files)}>
        Tarkista asiakirjat
      </Button>
    </Box>
  )
}
