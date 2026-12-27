import { useState } from 'react'
import { Box, Container, Divider, Title } from '@mantine/core'
import type { CheckResult } from './check/checkResult'
import { LandingPage } from './landing/LandingPage'
import { ProcessingView } from './processing/ProcessingView'
import { ResultsView } from './results/ResultsView'

export function App() {
  const [files, setFiles] = useState<File[]>([])
  const [result, setResult] = useState<CheckResult | null>(null)

  function returnToStart() {
    setFiles([])
    setResult(null)
  }

  function currentView() {
    if (result) return <ResultsView result={result} onReturn={returnToStart} />
    if (files.length > 0) return <ProcessingView files={files} onFinished={setResult} />
    return <LandingPage onCheck={setFiles} />
  }

  return (
    <>
      <Box h={4} bg="green" />
      <Container size="md" py="xl">
        <Title order={1} mb="md">Tilaajavastuu</Title>
        <Divider />
        {currentView()}
      </Container>
    </>
  )
}
