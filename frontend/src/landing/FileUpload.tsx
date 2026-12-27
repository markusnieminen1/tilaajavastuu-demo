import { useRef, useState } from 'react'
import { Alert, Box, Button, CloseButton, Group, Stack, Text } from '@mantine/core'
import { Dropzone, PDF_MIME_TYPE, type FileRejection } from '@mantine/dropzone'
import { IconFileTypePdf } from '@tabler/icons-react'
import classes from './FileUpload.module.css'

const MAX_FILE_SIZE_MB = 5
const MAX_FILE_COUNT = 4

type FileUploadProps = {
  files: File[]
  refusals: Map<File, string>
  onChange: (files: File[]) => void
}

export function FileUpload({ files, refusals, onChange }: FileUploadProps) {
  const openFileDialog = useRef<() => void>(null)
  const [rejection, setRejection] = useState<string | null>(null)

  function addFiles(newFiles: File[], rejections: FileRejection[]) {
    if (rejections.length > 0) {
      setRejection(`Jokaisen tiedoston pitää olla PDF ja enintään ${MAX_FILE_SIZE_MB} Mt.`)
      return
    }

    const newNames = newFiles.map((file) => file.name)
    const allFiles = [...files.filter((file) => !newNames.includes(file.name)), ...newFiles]
    if (allFiles.length > MAX_FILE_COUNT) {
      setRejection(`Voit lisätä enintään ${MAX_FILE_COUNT} tiedostoa.`)
      return
    }

    setRejection(null)
    onChange(allFiles)
  }

  return (
    <>
      <Text mb="sm">
        Käytä vain keksittyjä asiakirjoja. Älä lataa oikeiden yritysten tai ihmisten tietoja.
      </Text>
      <Dropzone
        accept={PDF_MIME_TYPE}
        maxSize={MAX_FILE_SIZE_MB * 1024 * 1024}
        className={classes.dropzone}
        openRef={openFileDialog}
        activateOnClick={false}
        enablePointerEvents
        rejectColor="gray"
        onDropAny={addFiles}
        onDrop={() => {}}
      >
        <Group>
          <Button variant="default" onClick={() => openFileDialog.current?.()}>
            Valitse tiedostot
          </Button>
          <Text>tai pudota ne tähän</Text>
        </Group>
        <Text c="gray.7" size="sm" mt="sm">
          Enintään {MAX_FILE_COUNT} PDF-tiedostoa, kukin enintään {MAX_FILE_SIZE_MB} Mt. Skannatut asiakirjat eivät käy.
        </Text>
      </Dropzone>
      {rejection && (
        <Alert color="red" variant="outline" mt="sm">
          Tiedostoja ei lisätty. {rejection}
        </Alert>
      )}
      {files.some((file) => refusals.has(file)) && (
        <Text role="alert" fw={600} mt="md">
          Tiedostoja ei hyväksytty. Vaihda tai poista merkityt tiedostot.
        </Text>
      )}
      {files.length > 0 && (
        <Stack gap="xs" mt="md">
          {files.map((file) => (
            <Box key={file.name} className={classes.file} mod={{ refused: refusals.has(file) }}>
              <Group gap="xs" wrap="nowrap">
                <IconFileTypePdf className={classes.fileIcon} size={20} stroke={1.5} aria-hidden />
                <Text size="sm" flex={1} truncate>{file.name}</Text>
                <CloseButton
                  size="sm"
                  aria-label={`Poista ${file.name}`}
                  onClick={() => onChange(files.filter((other) => other !== file))}
                />
              </Group>
              <Text size="sm" className={classes.reason}>{refusals.get(file)}</Text>
            </Box>
          ))}
        </Stack>
      )}
    </>
  )
}
