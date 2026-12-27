import { useRef, useState } from 'react'
import { Anchor, Box, Button, Group, Text } from '@mantine/core'
import { Dropzone, PDF_MIME_TYPE, type FileRejection } from '@mantine/dropzone'
import { FileRow } from '../FileRow'
import marks from '../marks.module.css'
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
          <Button variant="outline" color="dark" onClick={() => openFileDialog.current?.()}>
            Valitse tiedostot
          </Button>
          <Text>tai pudota ne tähän</Text>
        </Group>
        <Text c="gray.7" size="sm" mt="sm">
          Enintään {MAX_FILE_COUNT} PDF-tiedostoa, kukin enintään {MAX_FILE_SIZE_MB} Mt. Skannatut asiakirjat eivät käy.
        </Text>
      </Dropzone>
      <Text c="gray.7" size="sm" mt="xs">
        Käytä vain keksittyjä asiakirjoja. Älä lataa oikeiden yritysten tai ihmisten tietoja.
      </Text>
      {rejection && (
        <Text role="alert" mt="sm" className={marks.flag}>
          Tiedostoja ei lisätty. {rejection}
        </Text>
      )}
      {files.some((file) => refusals.has(file)) && (
        <Text role="alert" fw={600} mt="md" className={marks.flag}>
          Tiedostoja ei hyväksytty. Vaihda tai poista merkityt tiedostot.
        </Text>
      )}
      {files.length > 0 && (
        <Box mt="md">
          {files.map((file) => (
            <FileRow
              key={file.name}
              name={file.name}
              problem={refusals.get(file)}
              action={(
                <Anchor
                  component="button"
                  type="button"
                  c="dark"
                  underline="always"
                  aria-label={`Poista ${file.name}`}
                  onClick={() => onChange(files.filter((other) => other !== file))}
                >
                  Poista
                </Anchor>
              )}
            />
          ))}
        </Box>
      )}
    </>
  )
}
