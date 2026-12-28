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

export async function askQuestion(runId: string, question: string): Promise<Answer> {
  const response = await fetch(`/api/v1/runs/${runId}/questions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  }).catch(() => {
    throw new Error(CONNECTION_LOST)
  })
  // A proxy error has no JSON body
  const body = await response.json().catch(() => null)

  if (response.ok && body) return body
  throw new Error(typeof body?.detail === 'string' ? body.detail : NO_ANSWER)
}
