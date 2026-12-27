import { MantineProvider } from '@mantine/core'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test, vi } from 'vitest'
import { LandingPage } from './LandingPage'

const notCoveredMessage = 'Tilaajavastuulaki ei koske tätä sopimusta'
const user = userEvent.setup({ applyAccept: false })

const onCheck = vi.fn()

beforeEach(() => {
  render(<LandingPage onCheck={onCheck} />, { wrapper: MantineProvider })
})

function fileInput() {
  return document.querySelector<HTMLInputElement>('input[type="file"]')!
}

function checkButton() {
  return screen.getByRole<HTMLButtonElement>('button', { name: 'Tarkista asiakirjat' })
}

function pdf(name: string) {
  return new File(['content'], name, { type: 'application/pdf' })
}

test('upload is disabled when the page opens', () => {
  expect(fileInput().disabled).toBe(true)
  expect(checkButton().disabled).toBe(true)
  expect(screen.queryByRole('checkbox')).toBeNull()
})

test('each type shows only its own checkbox', async () => {
  await user.click(screen.getByLabelText('Alihankinta'))
  expect(screen.getAllByRole('checkbox')).toEqual([screen.getByLabelText(/9 000 €/)])

  await user.click(screen.getByLabelText('Vuokratyö'))
  expect(screen.getAllByRole('checkbox')).toEqual([screen.getByLabelText(/10 työpäivää/)])
})

test('checking the box shows the message and disables upload until unchecked', async () => {
  await user.click(screen.getByLabelText('Alihankinta'))
  await user.click(screen.getByRole('checkbox'))
  expect(screen.queryByText(notCoveredMessage)).not.toBeNull()
  expect(fileInput().disabled).toBe(true)

  await user.click(screen.getByRole('checkbox'))
  expect(screen.queryByText(notCoveredMessage)).toBeNull()
  expect(fileInput().disabled).toBe(false)
})

test('changing the type clears the checkbox and the files', async () => {
  await user.click(screen.getByLabelText('Alihankinta'))
  await user.upload(fileInput(), pdf('vero.pdf'))
  await screen.findByText('vero.pdf')
  await user.click(screen.getByRole('checkbox'))

  await user.click(screen.getByLabelText('Vuokratyö'))
  expect(screen.getByRole<HTMLInputElement>('checkbox').checked).toBe(false)
  expect(screen.queryByText('vero.pdf')).toBeNull()
})

test('files can be added in several drops and removed', async () => {
  await user.click(screen.getByLabelText('Alihankinta'))
  await user.upload(fileInput(), pdf('vero.pdf'))
  await screen.findByText('vero.pdf')
  await user.upload(fileInput(), pdf('elake.pdf'))
  await screen.findByText('elake.pdf')
  expect(screen.queryByText('vero.pdf')).not.toBeNull()
  expect(checkButton().disabled).toBe(false)

  await user.click(screen.getByRole('button', { name: 'Poista vero.pdf' }))
  expect(screen.queryByText('vero.pdf')).toBeNull()
  expect(screen.queryByText('elake.pdf')).not.toBeNull()
})

test('adding a file with the same name replaces the old one', async () => {
  await user.click(screen.getByLabelText('Alihankinta'))
  await user.upload(fileInput(), pdf('vero.pdf'))
  await screen.findByText('vero.pdf')
  await user.upload(fileInput(), [pdf('vero.pdf'), pdf('elake.pdf')])
  await screen.findByText('elake.pdf')
  expect(screen.getAllByText('vero.pdf')).toHaveLength(1)
})

test('nothing is added if one file is rejected', async () => {
  await user.click(screen.getByLabelText('Alihankinta'))
  await user.upload(fileInput(), [pdf('vero.pdf'), new File(['text'], 'muistio.txt')])
  await screen.findByRole('alert')
  expect(screen.queryByText('vero.pdf')).toBeNull()
  expect(checkButton().disabled).toBe(true)
})

test('the check starts with the chosen files', async () => {
  const file = pdf('vero.pdf')
  await user.click(screen.getByLabelText('Alihankinta'))
  await user.upload(fileInput(), file)
  await screen.findByText('vero.pdf')
  await user.click(checkButton())
  expect(onCheck).toHaveBeenCalledWith([file])
})
