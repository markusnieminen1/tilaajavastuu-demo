import { useState } from 'react'
import { Box, Container, Divider, Title } from '@mantine/core'
import { CheckView } from './check/CheckView'
import { createRun } from './check/runCheck'
import { LandingPage } from './landing/LandingPage'

export function App() {
  // Created on click, not in an effect, so StrictMode cannot start two runs
  const [run, setRun] = useState<Promise<string> | null>(null)

  return (
    <>
      <Box h={4} bg="green" />
      <Container size="md" py="xl">
        <Title order={1} mb="md">Tilaajavastuu</Title>
        <Divider />
        {run
          ? <CheckView run={run} onReturn={() => setRun(null)} />
          : <LandingPage onCheck={(request) => setRun(createRun(request))} />}
      </Container>
    </>
  )
}
