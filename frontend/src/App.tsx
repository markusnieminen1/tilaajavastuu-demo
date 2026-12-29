import { useState } from 'react'
import { Box, Container, Divider, Stack, Text, Title } from '@mantine/core'
import { CheckView } from './check/CheckView'
import type { RejectedFile } from './check/checkResult'
import { createRun, FilesRefused } from './check/runCheck'
import { LandingPage } from './landing/LandingPage'

function reasonsByFile(files: File[], refused: RejectedFile[]) {
  const reasons = new Map(refused.map(({ file, reason }) => [file, reason]))
  return new Map(files.flatMap((file) => {
    const reason = reasons.get(file.name)
    return reason ? [[file, reason] as const] : []
  }))
}

export function App() {
  // Created on click, not in an effect, so StrictMode cannot start two runs
  const [run, setRun] = useState<Promise<string> | null>(null)
  const [files, setFiles] = useState<File[]>([])
  // Keyed by the file itself, so a removed or replaced file loses its mark
  const [refusals, setRefusals] = useState(new Map<File, string>())

  function check(chosenFiles: File[]) {
    setFiles(chosenFiles)
    setRefusals(new Map())
    const created = createRun(chosenFiles)
    setRun(created)
    created.catch((error: Error) => {
      if (!(error instanceof FilesRefused)) return
      setRefusals(reasonsByFile(chosenFiles, error.files))
      setRun(null)
    })
  }

  function returnToStart() {
    setFiles([])
    setRun(null)
  }

  return (
    <>
      <Box h={4} bg="green" />
      <Container size="sm" py="xl">
        <Title order={1} size={run ? 'h2' : 'h1'}>Tilaajavastuu</Title>
        {!run && (
          <Stack gap="xs" mt="sm">
            <Text size="xl" lh="sm">
              Demo tarkistaa alihankkijan asiakirjoista neljä tilaajavastuulain vaatimusta.
              Näet, mikä on kunnossa, mikä ei ole ja mikä sinun pitää tarkistaa itse.
            </Text>
            <Text>Demo ei tarkista kaikkia lain vaatimuksia eikä asiakirjojen aitoutta.</Text>
          </Stack>
        )}
        <Divider mt="lg" />
        {run
          ? <CheckView run={run} onReturn={returnToStart} />
          : <LandingPage initialFiles={files} refusals={refusals} onCheck={check} />}
      </Container>
    </>
  )
}
