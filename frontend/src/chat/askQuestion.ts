import { readEvents } from './readEvents'
import type { Usage } from '../check/checkResult'
import { CONNECTION_LOST } from '../check/runCheck'

export const NO_ANSWER = 'Vastausta ei saatu. Yritä uudelleen.'

export type AnswerPart = {
  text: string
  sources: number[]
}

export type AnswerSource = {
  number: number
  source: string
  section: string | null
  title: string | null
  url: string | null
  quote: string
}

export type Answer = {
  question: string
  parts: AnswerPart[]
  sources: AnswerSource[]
  usage?: Usage | null
}

export async function askQuestion(
  runId: string,
  question: string,
  onDraft: (draft: string) => void,
): Promise<Answer> {
  const response = await fetch(`/api/v1/runs/${runId}/questions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  }).catch(() => {
    throw new Error(CONNECTION_LOST)
  })
  if (response.ok) return readAnswer(response, onDraft)

  // A proxy error has no JSON body
  const body = await response.json().catch(() => null)
  throw new Error(typeof body?.detail === 'string' ? body.detail : NO_ANSWER)
}

async function readAnswer(response: Response, onDraft: (draft: string) => void): Promise<Answer> {
  let draft = ''
  for await (const { type, data } of readEvents(response.body!)) {
    if (type === 'answer') return data
    if (type === 'failed') throw new Error(data.message)
    // What the model wrote before a search is not part of the answer
    draft = type === 'text' ? draft + data.text : ''
    onDraft(draft)
  }
  throw new Error(NO_ANSWER)
}
