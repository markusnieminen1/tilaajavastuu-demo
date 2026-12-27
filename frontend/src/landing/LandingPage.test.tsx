import { MantineProvider } from '@mantine/core'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test, vi } from 'vitest'
import { LandingPage } from './LandingPage'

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

test('upload is enabled when the page opens, and the check waits for a file', () => {
  expect(fileInput().disabled).toBe(false)
  expect(checkButton().disabled).toBe(true)
  expect(screen.queryByRole('radio')).toBeNull()
  expect(screen.queryByRole('checkbox')).toBeNull()
})

test('files can be added in several drops and removed', async () => {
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
  await user.upload(fileInput(), pdf('vero.pdf'))
  await screen.findByText('vero.pdf')
  await user.upload(fileInput(), [pdf('vero.pdf'), pdf('elake.pdf')])
  await screen.findByText('elake.pdf')
  expect(screen.getAllByText('vero.pdf')).toHaveLength(1)
})

test('nothing is added if one file is rejected', async () => {
  await user.upload(fileInput(), [pdf('vero.pdf'), new File(['text'], 'muistio.txt')])
  await screen.findByRole('alert')
  expect(screen.queryByText('vero.pdf')).toBeNull()
  expect(checkButton().disabled).toBe(true)
})

function pdfs(count: number) {
  return Array.from({ length: count }, (_, index) => pdf(`${index + 1}.pdf`))
}

test('exactly 10 files are accepted', async () => {
  await user.upload(fileInput(), pdfs(10))
  await screen.findByText('10.pdf')
  expect(screen.queryByRole('alert')).toBeNull()
  expect(checkButton().disabled).toBe(false)
})

test('11 files at once are not added', async () => {
  await user.upload(fileInput(), pdfs(11))
  expect((await screen.findByRole('alert')).textContent).toContain('Enintään 10 tiedostoa.')
  expect(screen.queryByText('1.pdf')).toBeNull()
  expect(checkButton().disabled).toBe(true)
})

test('an 11th file in a later drop is not added, but a replacement is', async () => {
  await user.upload(fileInput(), pdfs(10))
  await screen.findByText('10.pdf')
  await user.upload(fileInput(), pdf('11.pdf'))
  await screen.findByRole('alert')
  expect(screen.queryByText('11.pdf')).toBeNull()

  await user.upload(fileInput(), pdf('10.pdf'))
  await vi.waitFor(() => expect(screen.queryByRole('alert')).toBeNull())
  expect(screen.getAllByRole('button', { name: /^Poista/ })).toHaveLength(10)
})

test('the check starts with the chosen files', async () => {
  const file = pdf('vero.pdf')
  await user.upload(fileInput(), file)
  await screen.findByText('vero.pdf')
  await user.click(checkButton())
  expect(onCheck).toHaveBeenCalledWith([file])
})
