import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test } from 'vitest'
import App from './App'
import { answerWith } from './test-helpers'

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
