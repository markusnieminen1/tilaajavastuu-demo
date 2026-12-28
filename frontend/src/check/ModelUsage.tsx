import { Box, Text } from '@mantine/core'
import type { TokenUsage, Usage } from './checkResult'
import classes from './CheckView.module.css'

const count = new Intl.NumberFormat('fi-FI')
const dollars = new Intl.NumberFormat('fi-FI', {
  style: 'currency',
  currency: 'USD',
  currencyDisplay: 'narrowSymbol',
  minimumFractionDigits: 4,
  maximumFractionDigits: 4,
})

function describe(name: string, { calls, inputTokens, outputTokens, costUsd }: TokenUsage) {
  const cost = costUsd === null ? 'hinta ei tiedossa' : `noin ${dollars.format(costUsd)}`
  const tokens = `${count.format(inputTokens)} syöte- ja ${count.format(outputTokens)} vastaustokenia`

  return `${name}: ${calls === 1 ? '1 kutsu' : `${calls} kutsua`}, ${tokens}, ${cost}`
}

export function ModelUsage({ usage: { models, total } }: { usage: Usage }) {
  return (
    <Box className={classes.usage} mt="xl" pt="xs" fz="sm" c="gray.7">
      {models.map(({ model, ...used }) => <Text key={model} inherit>{describe(model, used)}</Text>)}
      {models.length > 1 && <Text inherit>{describe('Yhteensä', total)}</Text>}
      <Text inherit>Kustannus on arvio Anthropicin listahintojen mukaan.</Text>
    </Box>
  )
}
