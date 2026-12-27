import { useState } from 'react'
import { Box, Container, Divider, Title } from '@mantine/core'
import { CheckView } from './check/CheckView'
import { LandingPage } from './landing/LandingPage'

export function App() {
  const [files, setFiles] = useState<File[]>([])

  return (
    <>
      <Box h={4} bg="green" />
      <Container size="md" py="xl">
        <Title order={1} mb="md">Tilaajavastuu</Title>
        <Divider />
        {files.length > 0
          ? <CheckView onReturn={() => setFiles([])} />
          : <LandingPage onCheck={setFiles} />}
      </Container>
    </>
  )
}
