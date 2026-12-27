import type { ContractType } from '../lib/applicability'
import type { CheckProgress, CheckResult, Requirement } from './checkResult'

export const START_FAILED = 'Tarkistusta ei voitu aloittaa.'
export const CONNECTION_LOST = 'Yhteys palvelimeen katkesi.'

export type CheckRequest = {
  contractType: ContractType
  files: File[]
}

export async function createRun({ contractType, files }: CheckRequest): Promise<string> {
  const form = new FormData()
  form.append('contract_type', contractType)
  // The check cannot be started for a contract below the limit
  form.append('below_limit', 'false')
  files.forEach((file) => form.append('files', file))

  const response = await fetch('/api/v1/runs', { method: 'POST', body: form }).catch(() => {
    throw new Error(CONNECTION_LOST)
  })
  // A proxy error has no JSON body
  const body = await response.json().catch(() => null)

  if (response.ok) return body.id
  throw new Error(typeof body?.detail === 'string' ? body.detail : START_FAILED)
}

export function startCheck(
  run: Promise<string>,
  onProgress: (progress: CheckProgress) => void,
  onFinished: (result: CheckResult) => void,
  onFailed: (message: string) => void,
) {
  let source: EventSource | undefined
  let isStopped = false

  run.then(
    (id) => {
      if (!isStopped) source = followRun(id, onProgress, onFinished, onFailed)
    },
    (error: Error) => {
      if (!isStopped) onFailed(error.message)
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
  onFailed: (message: string) => void,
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
    onFailed(message)
  })
  // Left open, it would reconnect and receive every event again
  source.onerror = () => {
    source.close()
    onFailed(CONNECTION_LOST)
  }

  return source
}
