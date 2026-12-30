import { MantineProvider } from '@mantine/core'
import { fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test, vi } from 'vitest'
// The real styles decide whether the button can be clicked
import '@mantine/dropzone/styles.css'
import { LandingPage } from './LandingPage'

const user = userEvent.setup({ applyAccept: false })

const onCheck = vi.fn()

beforeEach(() => {
  render(<LandingPage initialFiles={[]} refusals={new Map()} onCheck={onCheck} />, { wrapper: MantineProvider })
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

test('the wanted documents are listed, and all but the register extract are marked as alpha', () => {
  const alpha = 'Alfaversio: testattu vain keksityillä asiakirjoilla.'
  expect(screen.getAllByRole('listitem').map((item) => item.textContent)).toEqual([
    `Todistus työtapaturma- ja ammattitautivakuutuksesta${alpha}`,
    `Todistus verojen maksamisesta tai verovelkatodistus${alpha}`,
    `Todistus työeläkevakuutuksesta${alpha}`,
    'Kaupparekisteriote',
  ])
})

test('the disclaimer about made-up documents is shown once, under the upload box', () => {
  const disclaimer = screen.getByText(
    'Käytä vain keksittyjä asiakirjoja. Älä lataa oikeiden yritysten tai ihmisten tietoja.',
  )
  const box = screen.getByText('tai pudota ne tähän')
  expect(box.compareDocumentPosition(disclaimer)).toBe(Node.DOCUMENT_POSITION_FOLLOWING)
})

test('a click on the button reaches the file input', async () => {
  const openDialog = vi.spyOn(fileInput(), 'click')
  await user.click(screen.getByRole('button', { name: 'Valitse tiedostot' }))
  expect(openDialog).toHaveBeenCalledTimes(1)
})

test('a chosen file is listed and can be checked', async () => {
  await user.upload(fileInput(), pdf('vero.pdf'))
  await screen.findByText('vero.pdf')
  expect(checkButton().disabled).toBe(false)
})

test('a file dropped on the box is listed and can be checked', async () => {
  const file = pdf('vero.pdf')
  fireEvent.drop(screen.getByText('tai pudota ne tähän'), {
    dataTransfer: {
      types: ['Files'],
      items: [{ kind: 'file', type: file.type, getAsFile: () => file }],
    },
  })
  await screen.findByText('vero.pdf')
  expect(checkButton().disabled).toBe(false)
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

test('exactly 4 files are accepted', async () => {
  await user.upload(fileInput(), pdfs(4))
  await screen.findByText('4.pdf')
  expect(screen.queryByRole('alert')).toBeNull()
  expect(checkButton().disabled).toBe(false)
})

test('5 files at once are not added', async () => {
  await user.upload(fileInput(), pdfs(5))
  expect((await screen.findByRole('alert')).textContent).toContain('enintään 4 tiedostoa.')
  expect(screen.queryByText('1.pdf')).toBeNull()
  expect(checkButton().disabled).toBe(true)
})

test('a 5th file in a later drop is not added, but a replacement is', async () => {
  await user.upload(fileInput(), pdfs(4))
  await screen.findByText('4.pdf')
  await user.upload(fileInput(), pdf('5.pdf'))
  await screen.findByRole('alert')
  expect(screen.queryByText('5.pdf')).toBeNull()

  await user.upload(fileInput(), pdf('4.pdf'))
  await vi.waitFor(() => expect(screen.queryByRole('alert')).toBeNull())
  expect(screen.getAllByRole('button', { name: /^Poista/ })).toHaveLength(4)
})

test('the check starts with the chosen files', async () => {
  const file = pdf('vero.pdf')
  await user.upload(fileInput(), file)
  await screen.findByText('vero.pdf')
  await user.click(checkButton())
  expect(onCheck).toHaveBeenCalledWith([file])
})
