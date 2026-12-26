import type { Reading } from '../shared/api'
import type { Stage } from '../shared/stages'
import type { Box } from './boxes'

export interface Photo {
  blob: Blob
  url: string
  width: number
  height: number
  credit?: { text: string; link: string }
}

export interface Pod {
  key: number
  box: Box
  reading: Reading | null
  problem: string | null
  /** What the people who marked the sample trays wrote down. */
  marked?: Stage
}

export interface Tray {
  photo: Photo | null
  pods: Pod[]
  selected: number | null
}

export const NO_TRAY: Tray = { photo: null, pods: [], selected: null }

export type Change =
  | { type: 'opened'; photo: Photo; pods: Pod[] }
  | { type: 'added'; pod: Pod }
  | { type: 'moved'; key: number; box: Box }
  | { type: 'read'; key: number; box: Box; reading: Reading }
  | { type: 'failed'; key: number; box: Box; problem: string }
  | { type: 'corrected'; key: number; reading: Reading }
  | { type: 'selected'; key: number | null }
  | { type: 'removed'; key: number }

export function change(tray: Tray, event: Change): Tray {
  const update = (key: number, next: (pod: Pod) => Pod): Tray => ({
    ...tray,
    pods: tray.pods.map((pod) => (pod.key === key ? next(pod) : pod)),
  })
  switch (event.type) {
    case 'opened':
      return { photo: event.photo, pods: event.pods, selected: null }
    case 'added':
      return { ...tray, pods: [...tray.pods, event.pod], selected: event.pod.key }
    case 'moved':
      return update(event.key, (pod) => ({ ...pod, box: event.box, reading: null, problem: null, marked: undefined }))
    case 'read':
      // An answer about where the pod used to be no longer counts.
      return update(event.key, (pod) =>
        pod.box === event.box ? { ...pod, reading: event.reading, problem: null } : pod,
      )
    case 'failed':
      return update(event.key, (pod) => (pod.box === event.box ? { ...pod, problem: event.problem } : pod))
    case 'corrected':
      return update(event.key, (pod) => ({ ...pod, reading: event.reading }))
    case 'selected':
      return { ...tray, selected: event.key }
    case 'removed':
      return { ...tray, pods: tray.pods.filter((pod) => pod.key !== event.key), selected: null }
  }
}
