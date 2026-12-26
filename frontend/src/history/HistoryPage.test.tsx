import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test } from 'vitest'
import type { HistoryRow } from '../shared/api'
import { answerWith, reading } from '../test-helpers'
import { HistoryPage } from './HistoryPage'

function row(id: number, more: Partial<HistoryRow> = {}): HistoryRow {
  return {
    ...reading('Ready'),
    id,
    tray_id: 1,
    created_at: '2026-01-02T10:00:00Z',
    image_filename: `tray-${id}.jpg`,
    image_width: 10,
    image_height: 10,
    box: { x: 0.5, y: 0.5, width: 1, height: 1 },
    ...more,
  }
}

test('it shows what was read and corrects it', async () => {
  answerWith((_, options) =>
    options?.method === 'PATCH' ? { ...reading('Ready'), corrected: 'young' } : [row(2), row(1, { sure: false })],
  )
  render(<HistoryPage />)
  const [, first, second] = await screen.findAllByRole('row')
  expect(first).toHaveTextContent('tray-2.jpg')
  expect(second).toHaveTextContent('not sure')
  await userEvent.selectOptions(within(first).getByRole('combobox'), 'Young')
  await waitFor(() => expect(within(first).getByRole('combobox')).toHaveValue('young'))
})

test('older readings are added below', async () => {
  const all = Array.from({ length: 60 }, (_, i) => row(60 - i))
  answerWith((path) => {
    const before = Number(new URLSearchParams(path.split('?')[1]).get('before') ?? 61)
    return all.filter(({ id }) => id < before).slice(0, 50)
  })
  render(<HistoryPage />)
  await userEvent.click(await screen.findByRole('button', { name: 'Show older ones' }))
  await waitFor(() => expect(screen.getAllByRole('row')).toHaveLength(61))
  expect(screen.queryByRole('button', { name: 'Show older ones' })).toBeNull()
})

test('the filter also applies to the file', async () => {
  const fetch = answerWith(() => [])
  render(<HistoryPage />)
  expect(await screen.findByText(/Nothing yet/)).toBeVisible()
  await userEvent.selectOptions(screen.getByLabelText('Stage'), 'Ready')
  expect(await screen.findByText(/No pod was read as that stage/)).toBeVisible()
  expect(fetch.mock.lastCall?.[0]).toContain('label=Ready')
  expect(screen.getByRole('link', { name: 'Download as CSV' })).toHaveAttribute('href', '/api/history.csv?label=Ready')
})

test('a failure can be tried again', async () => {
  let works = false
  answerWith(() => (works ? [row(1)] : new TypeError('no')))
  render(<HistoryPage />)
  expect(await screen.findByRole('alert')).toHaveTextContent('not answering')
  works = true
  await userEvent.click(screen.getByRole('button', { name: 'Try again' }))
  expect(await screen.findByText('tray-1.jpg')).toBeVisible()
  expect(screen.queryByRole('alert')).toBeNull()
})
