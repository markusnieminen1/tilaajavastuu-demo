import { useState } from 'react'
import { Box, Container, Divider, Stack, Text, Title } from '@mantine/core'
import { CheckView } from './check/CheckView'
import { createRun } from './check/runCheck'
import { LandingPage } from './landing/LandingPage'

export function App() {
  // Created on click, not in an effect, so StrictMode cannot start two runs
  const [run, setRun] = useState<Promise<string> | null>(null)
  const [files, setFiles] = useState<File[]>([])

  function check(chosenFiles: File[]) {
    setFiles(chosenFiles)
    setRun(createRun(chosenFiles))
  }

  function returnToStart() {
    setFiles([])
    setRun(null)
  }

  return (
    <>
      <Box h={4} bg="green" />
      <Container size="sm" py="xl">
        <Title order={1}>Tilaajavastuu</Title>
        {!run && (
          <Stack gap="xs" mt="xs">
            <Text>
              Demo tarkistaa alihankkijan asiakirjoista neljä tilaajavastuulain vaatimusta.
              Näet, mikä on kunnossa, mitä puuttuu ja mikä sinun pitää tarkistaa itse.
            </Text>
            <Text>Demo ei tarkista kaikkia lain vaatimuksia eikä asiakirjojen aitoutta.</Text>
          </Stack>
        )}
        <Divider mt="lg" />
        {run
          ? <CheckView run={run} onReturn={returnToStart} onChangeFiles={() => setRun(null)} />
          : <LandingPage initialFiles={files} onCheck={check} />}
      </Container>
    </>
  )
}
