import { useRef, useState, type KeyboardEvent, type SubmitEvent } from 'react'
import { Box, Button, Text, Textarea, Title } from '@mantine/core'
import marks from '../marks.module.css'
import { askQuestion, type Answer } from './askQuestion'
import classes from './Chat.module.css'
import { ChatAnswer, DraftAnswer } from './ChatAnswer'

const MAX_QUESTION_LENGTH = 500

type ChatProps = {
  run: Promise<string>
}

export function Chat({ run }: ChatProps) {
  const field = useRef<HTMLTextAreaElement>(null)
  const [question, setQuestion] = useState('')
  const [answers, setAnswers] = useState<Answer[]>([])
  const [draft, setDraft] = useState('')
  const [isAsking, setIsAsking] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const trimmed = question.trim()
  // Counted in characters like the backend does, not in UTF-16 units
  const length = [...trimmed].length
  const isTooLong = length > MAX_QUESTION_LENGTH
  const canAsk = length > 0 && !isTooLong && !isAsking

  async function ask(event: SubmitEvent) {
    event.preventDefault()
    if (!canAsk) return

    // The button is about to be disabled, which would drop the focus
    field.current!.focus()
    setIsAsking(true)
    setError(null)
    try {
      const answer = await askQuestion(await run, trimmed, setDraft)
      setAnswers((earlier) => [...earlier, answer])
      setQuestion('')
    } catch (failure) {
      setError((failure as Error).message)
    }
    setDraft('')
    setIsAsking(false)
  }

  return (
    <Box className={classes.chat} mt="xl" pt="md">
      <Title order={3}>Kysy tuloksesta, asiakirjoista tai laista</Title>
      <Text c="gray.7">Vastaukset kirjoittaa tekoäly. Tarkista ne lähteistä.</Text>
      <Box aria-live="polite">
        {answers.map((answer, index) => <ChatAnswer key={index} answer={answer} />)}
      </Box>
      {/* Outside the live region, or a screen reader would read every piece */}
      {draft && <DraftAnswer question={trimmed} text={draft} />}
      <form onSubmit={ask}>
        <Textarea
          ref={field}
          mt="md"
          label="Kysymys"
          autosize
          minRows={2}
          value={question}
          readOnly={isAsking}
          error={isTooLong && `Kysymys on liian pitkä: ${length}/${MAX_QUESTION_LENGTH} merkkiä.`}
          onChange={(event) => setQuestion(event.currentTarget.value)}
          onKeyDown={submitOnEnter}
        />
        <Button type="submit" variant="outline" color="dark" mt="sm" disabled={!canAsk}>Kysy</Button>
      </form>
      <Text role="status" mt="sm">{isAsking && 'Haetaan vastausta…'}</Text>
      {error && <Text role="alert" className={marks.flag}>{error}</Text>}
    </Box>
  )
}

function submitOnEnter(event: KeyboardEvent<HTMLTextAreaElement>) {
  if (event.key !== 'Enter' || event.shiftKey || event.nativeEvent.isComposing) return
  event.preventDefault()
  event.currentTarget.form!.requestSubmit()
}
