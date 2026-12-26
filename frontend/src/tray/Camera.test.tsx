import { render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { Camera } from './Camera'

const allow = (getUserMedia: () => Promise<unknown>) =>
  Object.defineProperty(navigator, 'mediaDevices', { value: { getUserMedia }, configurable: true })

test('closing the camera turns it off', async () => {
  const stop = vi.fn()
  allow(async () => ({ getTracks: () => [{ stop }] }))
  const { unmount } = render(<Camera onPhoto={vi.fn()} onClose={vi.fn()} />)
  await Promise.resolve()
  expect(stop).not.toHaveBeenCalled()
  unmount()
  expect(stop).toHaveBeenCalledOnce()
})

test('a camera that arrives after closing is turned off too', async () => {
  const stop = vi.fn()
  let give: (stream: unknown) => void = () => undefined
  allow(() => new Promise((resolve) => (give = resolve)))
  const { unmount } = render(<Camera onPhoto={vi.fn()} onClose={vi.fn()} />)
  unmount()
  give({ getTracks: () => [{ stop }] })
  await vi.waitFor(() => expect(stop).toHaveBeenCalledOnce())
})

test('without permission it says so', async () => {
  allow(() => Promise.reject(new Error('denied')))
  render(<Camera onPhoto={vi.fn()} onClose={vi.fn()} />)
  expect(await screen.findByRole('alert')).toHaveTextContent('did not give access')
})
