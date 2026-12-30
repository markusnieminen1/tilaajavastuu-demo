import { useState } from 'react'
import { Box, Button, List, Text } from '@mantine/core'
import { FileUpload } from './FileUpload'
import classes from './LandingPage.module.css'

const wantedDocuments = [
  { name: 'Todistus työtapaturma- ja ammattitautivakuutuksesta', isAlpha: true },
  { name: 'Todistus verojen maksamisesta tai verovelkatodistus', isAlpha: true },
  { name: 'Todistus työeläkevakuutuksesta', isAlpha: true },
  { name: 'Kaupparekisteriote', isAlpha: false },
]

type LandingPageProps = {
  initialFiles: File[]
  refusals: Map<File, string>
  onCheck: (files: File[]) => void
}

export function LandingPage({ initialFiles, refusals, onCheck }: LandingPageProps) {
  const [files, setFiles] = useState(initialFiles)

  return (
    <Box py="xl">
      <Text>Lisää nämä asiakirjat, kukin omana tiedostonaan. Ne saavat olla enintään kolme kuukautta vanhoja.</Text>
      <List role="list" listStyleType="none" mt="md" mb="xl" className={classes.documents}>
        {wantedDocuments.map(({ name, isAlpha }) => (
          <List.Item key={name}>
            {name}
            {isAlpha && (
              <Text size="sm" c="gray.7">Alfaversio: testattu vain keksityillä asiakirjoilla.</Text>
            )}
          </List.Item>
        ))}
      </List>
      <FileUpload files={files} refusals={refusals} onChange={setFiles} />
      <Button mt="lg" disabled={files.length === 0} onClick={() => onCheck(files)}>
        Tarkista asiakirjat
      </Button>
    </Box>
  )
}
