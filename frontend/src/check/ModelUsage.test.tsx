import { MantineProvider } from '@mantine/core'
import { render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import type { Usage } from './checkResult'
import { ModelUsage } from './ModelUsage'

const opus = { calls: 8, inputTokens: 12345, outputTokens: 678, costUsd: 0.06294 }

function show(usage: Usage) {
  render(<ModelUsage usage={usage} />, { wrapper: MantineProvider })
}

test('one model is shown with its tokens and estimated cost, without a total', () => {
  show({ models: [{ model: 'claude-opus-5-6', ...opus }], total: opus })

  screen.getByText('claude-opus-5-6: 8 kutsua, 12 345 syöte- ja 678 vastaustokenia, noin 0,0629 $')
  screen.getByText('Kustannus on arvio Anthropicin listahintojen mukaan.')
  expect(screen.queryByText(/Yhteensä/)).toBeNull()
})

test('an unknown price is never shown as zero', () => {
  const unknown = { calls: 1, inputTokens: 10, outputTokens: 2, costUsd: null }
  show({
    models: [{ model: 'claude-next', ...unknown }, { model: 'claude-opus-5-6', ...opus }],
    total: { calls: 9, inputTokens: 12355, outputTokens: 680, costUsd: null },
  })

  screen.getByText('claude-next: 1 kutsu, 10 syöte- ja 2 vastaustokenia, hinta ei tiedossa')
  screen.getByText('Yhteensä: 9 kutsua, 12 355 syöte- ja 680 vastaustokenia, hinta ei tiedossa')
  expect(screen.queryByText(/0,0000/)).toBeNull()
})
