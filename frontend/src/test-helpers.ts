import { vi } from 'vitest'
import type { Reading } from './shared/api'
import { ANSWERS, type Answer } from './shared/stages'

export function reading(label: Answer = 'Ready', more: Partial<Reading> = {}): Reading {
  const chances = Object.fromEntries(ANSWERS.map((key) => [key, key === label ? 0.9 : 0.02]))
  return {
    id: 1,
    label,
    confidence: 0.9,
    sure: true,
    probabilities: chances as Reading['probabilities'],
    model: 'test',
    corrected: null,
    ...more,
  }
}

type Answerer = (path: string, options?: RequestInit) => unknown

/** Answers the requests of the page. An Error stands for a server that is not there. */
export function answerWith(answerer: Answerer) {
  const fetch = vi.fn(async (path: string, options?: RequestInit) => {
    const answer = await answerer(path, options)
    if (answer instanceof Error) throw answer
    if (answer instanceof Response) return answer
    if (answer instanceof Blob) return { ok: true, blob: async () => answer } as Response
    return new Response(JSON.stringify(answer))
  })
  vi.stubGlobal('fetch', fetch)
  return fetch
}

export const refusal = (status: number, detail: string) => new Response(JSON.stringify({ detail }), { status })
