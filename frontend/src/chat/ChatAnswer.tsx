import { useId } from 'react'
import { Anchor, Box, List, Text, Title } from '@mantine/core'
import { ModelUsage } from '../check/ModelUsage'
import marks from '../marks.module.css'
import type { Answer, AnswerSource } from './askQuestion'
import classes from './Chat.module.css'

export function ChatAnswer({ answer: { question, parts, sources, usage } }: { answer: Answer }) {
  const id = useId()
  const sourceId = (number: number) => `${id}-${number}`

  return (
    <Box className={classes.answer} py="md">
      <Title order={4} className={classes.text}>{question}</Title>
      <Text className={classes.text} mt="xs">
        {parts.map((part, index) => (
          <span key={index}>
            {part.text}
            {part.sources.map((number) => (
              <Anchor key={number} href={`#${sourceId(number)}`} c="dark" underline="always" aria-label={`Lähde ${number}`}>
                [{number}]
              </Anchor>
            ))}
          </span>
        ))}
      </Text>
      {sources.length > 0
        ? (
          <List listStyleType="none" spacing="sm" mt="md" styles={{ itemWrapper: { display: 'block' } }}>
            {sources.map((source) => (
              <List.Item key={source.number} id={sourceId(source.number)}>
                <Source source={source} />
              </List.Item>
            ))}
          </List>
        )
        : (
          <Text className={marks.warning} mt="md">
            Vastauksessa ei viitata lähteeseen. Älä luota vastaukseen tarkistamatta.
          </Text>
        )}
      {usage && <ModelUsage usage={usage} />}
    </Box>
  )
}

export function DraftAnswer({ question, text }: { question: string, text: string }) {
  return (
    <Box className={classes.answer} py="md">
      <Title order={4} className={classes.text}>{question}</Title>
      <Text className={classes.text} mt="xs">{text}</Text>
    </Box>
  )
}

function Source({ source: { number, source, section, title, url, quote } }: { source: AnswerSource }) {
  return (
    <Box className={classes.text} fz="sm">
      <Text inherit fw={600}>[{number}] {[section, title].filter(Boolean).join(' ')}</Text>
      <Text inherit>”{quote}”</Text>
      <Text inherit c="gray.7">
        {url && isWebLink(url)
          ? <Anchor inherit href={url} target="_blank" rel="noreferrer" c="dark" underline="always">{source}</Anchor>
          : source}
      </Text>
    </Box>
  )
}

function isWebLink(url: string) {
  return /^https?:\/\//i.test(url)
}
