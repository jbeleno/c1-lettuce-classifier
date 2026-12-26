import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import App from './App'
import { answerWith, reading } from './test-helpers'

test('each page has its address, and going back works', async () => {
  answerWith((path) => (path.endsWith('samples.json') ? new Error('none') : []))
  render(<App />)
  await userEvent.click(screen.getByRole('link', { name: 'History' }))
  expect(window.location.pathname).toBe('/history')
  expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('History')
  expect(screen.getByRole('link', { name: 'History' })).toHaveAttribute('aria-current', 'page')
  expect(document.title).toMatch(/^History/)
  window.history.back()
  expect(await screen.findByRole('heading', { name: 'Which lettuces are ready?' })).toBeVisible()
})

test('your photo and its rings are still there after a look at the history', async () => {
  answerWith((path) => {
    if (path.endsWith('samples.json')) return { credit: { text: 'x', link: 'x' }, trays: [] }
    return path.startsWith('/api/trays') ? { id: 1, readings: [reading('Ready')] } : []
  })
  vi.stubGlobal('URL', Object.assign(URL, { createObjectURL: () => 'blob:mine', revokeObjectURL: vi.fn() }))
  HTMLImageElement.prototype.decode = vi.fn(async () => undefined)
  render(<App />)
  await userEvent.click(screen.getByRole('link', { name: 'Tray' }))
  await userEvent.upload(screen.getByLabelText('Use your own photo'), new File(['x'], 'mine.png', { type: 'image/png' }))
  await userEvent.click(await screen.findByRole('button', { name: 'Add a ring in the middle' }))
  await screen.findByRole('button', { name: /^Pod 1: Ready/ })
  await userEvent.click(screen.getByRole('link', { name: 'History' }))
  await userEvent.click(screen.getByRole('link', { name: 'Tray' }))
  expect(screen.getByRole('button', { name: /^Pod 1: Ready/ })).toBeVisible()
  expect(URL.revokeObjectURL).not.toHaveBeenCalled()
})
