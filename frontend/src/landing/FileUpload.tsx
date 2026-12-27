import { useState } from 'react'
import { CloseButton, Group, Text } from '@mantine/core'
import { Dropzone, PDF_MIME_TYPE, type FileRejection } from '@mantine/dropzone'
import { IconFileTypePdf } from '@tabler/icons-react'
import classes from './FileUpload.module.css'

const MAX_FILE_SIZE_MB = 5
const MAX_FILE_COUNT = 10

type FileUploadProps = {
  disabled: boolean
  files: File[]
  onChange: (files: File[]) => void
}

export function FileUpload({ disabled, files, onChange }: FileUploadProps) {
  const [rejection, setRejection] = useState<string | null>(null)

  function addFiles(newFiles: File[], rejections: FileRejection[]) {
    if (rejections.length > 0) {
      setRejection(`Vain PDF-tiedostot, enintään ${MAX_FILE_SIZE_MB} Mt.`)
      return
    }

    const newNames = newFiles.map((file) => file.name)
    const allFiles = [...files.filter((file) => !newNames.includes(file.name)), ...newFiles]
    if (allFiles.length > MAX_FILE_COUNT) {
      setRejection(`Enintään ${MAX_FILE_COUNT} tiedostoa.`)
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
        disabled={disabled}
        className={classes.dropzone}
        rejectColor="gray"
        onDropAny={addFiles}
        onDrop={() => {}}
      >
        <Text ta="center" py="xl">Pudota PDF-tiedostot tähän tai valitse ne</Text>
      </Dropzone>
      <Text c="gray.7" size="sm" mt="xs">
        Älä lataa Demoon tiedostoja, jotka sisältävät yksityistä tietoa.
      </Text>
      {rejection && (
        <Text role="alert" size="sm" mt="xs">
          Tiedostoja ei lisätty. {rejection}
        </Text>
      )}
      {files.map((file) => (
        <Group key={file.name} gap="xs" wrap="nowrap" mt="xs">
          <IconFileTypePdf className={classes.fileIcon} size={20} stroke={1.5} aria-hidden />
          <Text size="sm" flex={1} truncate>{file.name}</Text>
          <CloseButton
            size="sm"
            aria-label={`Poista ${file.name}`}
            onClick={() => onChange(files.filter((other) => other !== file))}
          />
        </Group>
      ))}
    </>
  )
}
