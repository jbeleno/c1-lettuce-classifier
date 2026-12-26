import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import type { Reading } from '../shared/api'
import { answerWith, reading, refusal } from '../test-helpers'
import { TrayPage } from './TrayPage'
import { useTray } from './useTray'

const Page = () => <TrayPage tools={useTray()} />

const places = [
  { x: 0.2, y: 0.5, width: 0.2, height: 0.2, marked: 'Ready' },
  { x: 0.7, y: 0.5, width: 0.2, height: 0.2, marked: 'young' },
]
const samples = {
  credit: { text: 'Somebody, CC BY 4.0', link: 'https://example.org' },
  trays: [{ file: 'one.jpg', name: 'First tray', width: 100, height: 100, boxes: places }],
}

let readTray: (form: FormData) => unknown
let removed: string[]

beforeEach(() => {
  removed = []
  readTray = () => ({ id: null, readings: [reading('Ready'), reading('pod', { sure: false })] })
  answerWith((path, options) => {
    if (path === '/samples/samples.json') return samples
    if (path === '/samples/one.jpg') return new Blob(['photo'])
    if (options?.method === 'DELETE') {
      removed.push(path)
      return new Response(null, { status: 204 })
    }
    if (path.startsWith('/api/readings/')) {
      return reading('Ready', { corrected: JSON.parse(options?.body as string).stage })
    }
    return readTray(options?.body as FormData)
  })
  vi.stubGlobal('URL', Object.assign(URL, { createObjectURL: () => 'blob:mine', revokeObjectURL: vi.fn() }))
  vi.spyOn(HTMLImageElement.prototype, 'naturalWidth', 'get').mockReturnValue(200)
  vi.spyOn(HTMLImageElement.prototype, 'naturalHeight', 'get').mockReturnValue(100)
  HTMLImageElement.prototype.decode = vi.fn(async () => undefined)
  HTMLElement.prototype.setPointerCapture = vi.fn()
})

afterEach(() => vi.restoreAllMocks())

async function openOwnPhoto() {
  render(<Page />)
  await screen.findByRole('button', { name: /^Pod 1: Ready/ })
  await userEvent.upload(screen.getByLabelText('Use your own photo'), new File(['x'], 'mine.png', { type: 'image/png' }))
  await screen.findByText(/Tap each pod/)
}

test('the first tray is read without touching anything, and leaves no trace', async () => {
  const forms: FormData[] = []
  const answer = readTray
  readTray = (form) => (forms.push(form), answer(form))
  render(<Page />)
  expect(await screen.findByRole('button', { name: /^Pod 1: Ready, 90.%$/ })).toBeVisible()
  expect(screen.getByRole('button', { name: /^Pod 2: Sown, 90.%, not sure$/ })).toBeVisible()
  expect(screen.getByText(/1 with a dashed ring/)).toBeVisible()
  expect(screen.getByRole('link', { name: 'Somebody, CC BY 4.0' })).toBeVisible()
  expect(forms).toHaveLength(1)
  expect(forms[0].get('keep')).toBe('false')
})

test('a pod of a sample shows what people said', async () => {
  render(<Page />)
  await userEvent.click(await screen.findByRole('button', { name: /^Pod 2/ }))
  const panel = screen.getByRole('region', { name: 'Pod 2' })
  expect(within(panel).getByText(/said “Young”/)).toBeVisible()
  expect(within(panel).getByText(/not sure: look at it yourself/)).toBeVisible()
  expect(screen.queryByRole('region', { name: 'Pod 1' })).toBeNull()
  await userEvent.click(document.querySelectorAll('.photo .mark')[0])
  expect(screen.getByRole('region', { name: 'Pod 1' })).toBeVisible()
  await userEvent.click(document.querySelectorAll('.photo .mark')[1])
  const best = screen.getByRole('region', { name: 'Pod 2' }).querySelector<HTMLElement>('[data-best=true] .fill')
  expect(best?.style.width).toBe('90%')
})

test('the tray that was asked for last wins, even if the other one takes longer', async () => {
  samples.trays.push({ ...samples.trays[0], file: 'slow.jpg', name: 'Slow tray' })
  let arrive: (response: Response) => void = () => undefined
  const usual = globalThis.fetch
  render(<Page />)
  await screen.findByRole('button', { name: /^Pod 1: Ready/ })
  vi.stubGlobal('fetch', (path: string, options?: RequestInit) =>
    path === '/samples/slow.jpg' ? new Promise<Response>((done) => (arrive = done)) : usual(path, options),
  )
  await userEvent.click(screen.getByRole('button', { name: /Slow tray/ }))
  await userEvent.upload(screen.getByLabelText('Use your own photo'), new File(['x'], 'mine.png', { type: 'image/png' }))
  await screen.findByText(/Tap each pod/)
  await act(async () => arrive({ ok: true, blob: async () => new Blob(['late']) } as Response))
  expect(screen.getByText(/Tap each pod/)).toBeVisible()
  samples.trays.pop()
})

test('while the camera is open nothing of the tray before is next to it, and closing it brings it back', async () => {
  vi.stubGlobal('navigator', { mediaDevices: { getUserMedia: () => new Promise(() => undefined) } })
  render(<Page />)
  await userEvent.click(await screen.findByRole('button', { name: /^Pod 1: Ready/ }))
  expect(screen.getByRole('region', { name: 'Pod 1' })).toBeVisible()

  fireEvent.click(screen.getByRole('button', { name: 'Open the camera' }))
  expect(screen.queryByRole('region')).toBeNull()
  expect(screen.queryByText(/Tap a ring|dashed ring|It never saw this tray/)).toBeNull()
  expect(screen.getByRole('button', { name: /First tray/ })).toHaveAttribute('aria-pressed', 'false')
  expect(screen.getByText(/Hold the camera above the tray/)).toBeVisible()

  fireEvent.click(screen.getByRole('button', { name: 'Close the camera' }))
  expect(screen.getByRole('region', { name: 'Pod 1' })).toBeVisible()
  expect(screen.getByRole('region', { name: 'Pods at each stage' })).toBeVisible()
})

test('a tray that could not be read says nothing while the camera is open', async () => {
  vi.stubGlobal('navigator', { mediaDevices: { getUserMedia: () => new Promise(() => undefined) } })
  readTray = () => new TypeError('Failed to fetch')
  render(<Page />)
  expect(await screen.findByRole('alert')).toBeVisible()
  fireEvent.click(screen.getByRole('button', { name: 'Open the camera' }))
  expect(screen.queryByRole('alert')).toBeNull()
})

test('tapping your own photo reads that pod, and it can be corrected', async () => {
  await openOwnPhoto()
  readTray = () => ({ id: 1, readings: [reading('Ready')] })
  await userEvent.click(screen.getByRole('button', { name: 'Add a ring in the middle' }))
  await screen.findByRole('button', { name: /^Pod 1: Ready, 90.%$/ })
  await userEvent.selectOptions(screen.getByLabelText('It really is'), 'Young')
  await waitFor(() => expect(screen.getByLabelText('It really is')).toHaveValue('young'))
  const summary = screen.getByRole('region', { name: 'Pods at each stage' })
  expect(within(summary).getByText('Young').closest('li')).toHaveTextContent('1')
})

test('a ring moves with the keyboard and only the last place is read', async () => {
  await openOwnPhoto()
  const places: { x: number }[] = []
  readTray = (form) => {
    places.push(JSON.parse(form.get('boxes') as string)[0])
    return { id: 1, readings: [reading('Ready')] as Reading[] }
  }
  await userEvent.click(screen.getByRole('button', { name: 'Add a ring in the middle' }))
  const ring = await screen.findByRole('button', { name: /^Pod 1: Ready/ })
  for (let i = 0; i < 5; i++) fireEvent.keyDown(ring, { key: 'ArrowRight' })
  await waitFor(() => expect(places).toHaveLength(2))
  expect(places[1].x).toBeCloseTo(0.55)
  fireEvent.keyDown(ring, { key: 'Delete' })
  expect(screen.queryByRole('button', { name: /^Pod 1/ })).toBeNull()
})

test('the history keeps one reading per pod, wherever its ring went', async () => {
  await openOwnPhoto()
  let id = 0
  readTray = () => ({ id: ++id, readings: [reading('Ready', { id })] })
  await userEvent.click(screen.getByRole('button', { name: 'Add a ring in the middle' }))
  fireEvent.keyDown(await screen.findByRole('button', { name: /^Pod 1: Ready/ }), { key: 'ArrowRight' })
  await waitFor(() => expect(removed).toEqual(['/api/readings/1']))
  fireEvent.keyDown(await screen.findByRole('button', { name: /^Pod 1: Ready/ }), { key: 'Delete' })
  await waitFor(() => expect(removed).toEqual(['/api/readings/1', '/api/readings/2']))
})

test('what a person said of a pod stays in the history when its ring moves', async () => {
  await openOwnPhoto()
  readTray = () => ({ id: 1, readings: [reading('Ready', { id: 1 })] })
  await userEvent.click(screen.getByRole('button', { name: 'Add a ring in the middle' }))
  await userEvent.selectOptions(await screen.findByLabelText('It really is'), 'young')
  await waitFor(() => expect(screen.getByLabelText('It really is')).toHaveValue('young'))
  fireEvent.keyDown(screen.getByRole('button', { name: /^Pod 1: Ready/ }), { key: 'ArrowRight' })
  await screen.findByRole('button', { name: /^Pod 1: Ready/ })
  expect(removed).toEqual([])
})

test('an answer that arrives after its ring moved leaves the history too', async () => {
  await openOwnPhoto()
  let arrive: (tray: unknown) => void = () => undefined
  readTray = () => new Promise((done) => (arrive = done))
  await userEvent.click(screen.getByRole('button', { name: 'Add a ring in the middle' }))
  fireEvent.keyDown(screen.getByRole('button', { name: /^Pod 1/ }), { key: 'ArrowRight' })
  await act(async () => arrive({ id: 7, readings: [reading('Ready', { id: 7 })] }))
  await waitFor(() => expect(removed).toEqual(['/api/readings/7']))
})

test('when the reader does not answer it says so, and it can be tried again', async () => {
  const answer = readTray
  readTray = () => new TypeError('Failed to fetch')
  render(<Page />)
  expect(await screen.findByRole('alert')).toHaveTextContent('The reader is not answering')
  readTray = answer
  await userEvent.click(screen.getByRole('button', { name: 'Try again' }))
  expect(await screen.findByRole('button', { name: /^Pod 1: Ready/ })).toBeVisible()
  expect(screen.queryByRole('alert')).toBeNull()
})

test('the reason of a refusal reaches the person', async () => {
  readTray = () => refusal(400, 'the photo is damaged or incomplete')
  render(<Page />)
  expect(await screen.findByRole('alert')).toHaveTextContent('The photo is damaged or incomplete')
})

test('a file that is not a photo is explained and keeps the tray', async () => {
  render(<Page />)
  await screen.findByRole('button', { name: /^Pod 1: Ready/ })
  HTMLImageElement.prototype.decode = vi.fn(async () => Promise.reject(new Error('no')))
  await userEvent.upload(screen.getByLabelText('Use your own photo'), new File(['x'], 'a.png', { type: 'image/png' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('not a photo this browser can open')
  expect(screen.getByRole('button', { name: /^Pod 1: Ready/ })).toBeVisible()
})
