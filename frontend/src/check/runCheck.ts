import type { CheckProgress, CheckResult, RejectedFile, Requirement } from './checkResult'

export const START_FAILED = 'Tarkistusta ei voitu aloittaa.'
export const CONNECTION_LOST = 'Yhteys palvelimeen katkesi.'

// The named files have to be changed before a new try
export class FilesRefused extends Error {
  files: RejectedFile[]

  constructor(message: string, files: RejectedFile[]) {
    super(message)
    this.files = files
  }
}

export async function createRun(files: File[]): Promise<string> {
  const form = new FormData()
  files.forEach((file) => form.append('files', file))

  const response = await fetch('/api/v1/runs', { method: 'POST', body: form }).catch(() => {
    throw new Error(CONNECTION_LOST)
  })
  // A proxy error has no JSON body
  const body = await response.json().catch(() => null)

  if (response.ok) return body.id
  if (typeof body?.detail !== 'string') throw new Error(START_FAILED)
  throw body.files ? new FilesRefused(body.detail, body.files) : new Error(body.detail)
}

export function startCheck(
  run: Promise<string>,
  onProgress: (progress: CheckProgress) => void,
  onFinished: (result: CheckResult) => void,
  onFailed: (error: Error) => void,
) {
  let source: EventSource | undefined
  let isStopped = false

  run.then(
    (id) => {
      if (!isStopped) source = followRun(id, onProgress, onFinished, onFailed)
    },
    (error: Error) => {
      if (!isStopped) onFailed(error)
    },
  )

  return () => {
    isStopped = true
    source?.close()
  }
}

function followRun(
  id: string,
  onProgress: (progress: CheckProgress) => void,
  onFinished: (result: CheckResult) => void,
  onFailed: (error: Error) => void,
) {
  const source = new EventSource(`/api/v1/runs/${id}/events`)
  let progress: CheckProgress = { completedSteps: 0, requirements: [] }

  function on<Data>(type: string, handle: (data: Data) => void) {
    source.addEventListener(type, (event) => handle(JSON.parse((event as MessageEvent).data)))
  }

  function update(changes: Partial<CheckProgress>) {
    progress = { ...progress, ...changes }
    onProgress(progress)
  }

  on<{ completedSteps: number }>('step', ({ completedSteps }) => update({ completedSteps }))
  on<Requirement>('requirement', (requirement) =>
    update({ requirements: [...progress.requirements, requirement] }))
  on<CheckResult>('finished', (result) => {
    source.close()
    onFinished(result)
  })
  on<{ message: string }>('failed', ({ message }) => {
    source.close()
    onFailed(new Error(message))
  })
  // Left open, it would reconnect and receive every event again
  source.onerror = () => {
    source.close()
    onFailed(new Error(CONNECTION_LOST))
  }

  return source
}
