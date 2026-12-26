import { expect, test } from 'vitest'
import { reading } from '../test-helpers'
import { change, NO_TRAY, type Photo, type Pod } from './trayState'

const box = { x: 0.5, y: 0.5, width: 0.2, height: 0.2 }
const pod: Pod = { key: 1, box, reading: null, problem: null, marked: 'Ready' }
const photo: Photo = { blob: new Blob(), url: 'x', width: 10, height: 10 }
const opened = change(NO_TRAY, { type: 'opened', photo, pods: [pod] })

test('an answer about where a pod used to be is ignored', () => {
  const next = { ...box, x: 0.6 }
  const moved = change(opened, { type: 'moved', key: 1, box: next })
  expect(change(moved, { type: 'read', key: 1, box, reading: reading() }).pods[0].reading).toBeNull()
  expect(change(moved, { type: 'read', key: 1, box: next, reading: reading() }).pods[0].reading).not.toBeNull()
})

test('a pod that moves is no longer the one that people labelled', () => {
  const moved = change(opened, { type: 'moved', key: 1, box: { ...box, x: 0.6 } })
  expect(moved.pods[0].marked).toBeUndefined()
})

test('a new pod is selected and removing it leaves none selected', () => {
  const added = change(opened, { type: 'added', pod: { ...pod, key: 2 } })
  expect(added.selected).toBe(2)
  const removed = change(added, { type: 'removed', key: 2 })
  expect(removed.pods).toHaveLength(1)
  expect(removed.selected).toBeNull()
})
