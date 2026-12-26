import type { Answer, Stage } from './stages'
import type { Box } from '../tray/boxes'

export interface Reading {
  id: number | null
  label: Answer
  confidence: number
  sure: boolean
  probabilities: Record<Answer, number>
  model: string
  corrected: Stage | null
}

export interface HistoryRow extends Reading {
  id: number
  tray_id: number
  created_at: string
  image_filename: string | null
  image_width: number
  image_height: number
  box: Box
}

async function ask<T>(path: string, options?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(`/api${path}`, options)
  } catch (cause) {
    if (cause instanceof DOMException && cause.name === 'AbortError') throw cause
    throw new Error('The reader is not answering. Is it still running?', { cause })
  }
  if (response.status === 204) return undefined as T
  if (response.ok) return response.json() as Promise<T>
  const body = (await response.json().catch(() => null)) as { detail?: unknown } | null
  const reason = typeof body?.detail === 'string' ? body.detail : `error ${response.status}`
  throw new Error(reason.charAt(0).toUpperCase() + reason.slice(1))
}

export async function readPods(photo: Blob, boxes: Box[], keep: boolean, signal?: AbortSignal): Promise<Reading[]> {
  const form = new FormData()
  form.append('file', photo, photo instanceof File ? photo.name : 'camera.jpg')
  form.append('boxes', JSON.stringify(boxes.map(({ x, y, width, height }) => ({ x, y, width, height }))))
  form.append('keep', String(keep))
  return (await ask<{ readings: Reading[] }>('/trays', { method: 'POST', body: form, signal })).readings
}

export function correct(reading: number, stage: Stage | null): Promise<Reading> {
  const headers = { 'Content-Type': 'application/json' }
  return ask(`/readings/${reading}`, { method: 'PATCH', headers, body: JSON.stringify({ stage }) })
}

export const takeOut = (reading: number): Promise<void> => ask(`/readings/${reading}`, { method: 'DELETE' })

export function getHistory(label: Answer | '', before?: number): Promise<HistoryRow[]> {
  const query = new URLSearchParams({ limit: '50' })
  if (label) query.set('label', label)
  if (before) query.set('before', String(before))
  return ask(`/history?${query}`)
}

export const getMeasures = <T,>(): Promise<T> => ask('/metrics')
