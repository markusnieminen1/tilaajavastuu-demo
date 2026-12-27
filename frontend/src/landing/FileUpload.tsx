import { useState } from 'react'
import { CloseButton, Group, Text } from '@mantine/core'
import { Dropzone, PDF_MIME_TYPE, type FileRejection } from '@mantine/dropzone'
import { IconFileTypePdf } from '@tabler/icons-react'
import classes from './FileUpload.module.css'

const MAX_FILE_SIZE_MB = 5

type FileUploadProps = {
  disabled: boolean
  files: File[]
  onChange: (files: File[]) => void
}

export function FileUpload({ disabled, files, onChange }: FileUploadProps) {
  const [hasRejectedFiles, setHasRejectedFiles] = useState(false)

  function addFiles(newFiles: File[], rejections: FileRejection[]) {
    setHasRejectedFiles(rejections.length > 0)
    if (rejections.length > 0) return

    const newNames = newFiles.map((file) => file.name)
    onChange([...files.filter((file) => !newNames.includes(file.name)), ...newFiles])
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
      {hasRejectedFiles && (
        <Text role="alert" size="sm" mt="xs">
          Tiedostoja ei lisätty. Vain PDF-tiedostot, enintään {MAX_FILE_SIZE_MB} Mt.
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
