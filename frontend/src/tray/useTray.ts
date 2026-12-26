import { useCallback, useEffect, useReducer, useRef } from 'react'
import { correct, readPods, takeOut, type Reading } from '../shared/api'
import type { Stage } from '../shared/stages'
import type { Box } from './boxes'
import { change, NO_TRAY, type Photo, type Pod } from './trayState'

export interface MarkedBox {
  box: Box
  marked?: Stage
}

const WAIT_WHILE_MOVING = 250

const message = (problem: unknown) => (problem instanceof Error ? problem.message : 'Something went wrong')

/** The history keeps one row per pod: what was read where the ring no longer is leaves it. */
function forget(reading: Reading | null | undefined) {
  if (reading?.id != null) void takeOut(reading.id).catch(() => undefined)
}

export function useTray() {
  const [tray, send] = useReducer(change, NO_TRAY)
  const latest = useRef(tray)
  useEffect(() => {
    latest.current = tray
  }, [tray])
  const nextKey = useRef(1)
  const waiting = useRef(new Map<number, number>())
  const isSample = tray.photo?.credit !== undefined

  const read = useCallback(async (photo: Photo, pods: Pod[]) => {
    if (pods.length === 0) return
    try {
      const boxes = pods.map((pod) => pod.box)
      const readings = await readPods(photo.blob, boxes, photo.credit === undefined)
      pods.forEach((pod, i) => {
        send({ type: 'read', key: pod.key, box: pod.box, reading: readings[i] })
        const { photo: shown, pods: rings } = latest.current
        if (shown === photo && !rings.some((ring) => ring.box === pod.box)) forget(readings[i])
      })
    } catch (problem) {
      pods.forEach((pod) => send({ type: 'failed', key: pod.key, box: pod.box, problem: message(problem) }))
    }
  }, [])

  useEffect(() => {
    const timers = waiting.current
    return () => timers.forEach((timer) => window.clearTimeout(timer))
  }, [])

  const url = tray.photo?.url
  useEffect(() => () => (url?.startsWith('blob:') ? URL.revokeObjectURL(url) : undefined), [url])

  function open(photo: Photo, boxes: MarkedBox[] = []) {
    const pods = boxes.map((one) => ({ ...one, key: nextKey.current++, reading: null, problem: null }))
    send({ type: 'opened', photo, pods })
    void read(photo, pods)
  }

  function add(box: Box) {
    if (!tray.photo) return
    const pod: Pod = { key: nextKey.current++, box, reading: null, problem: null }
    send({ type: 'added', pod })
    void read(tray.photo, [pod])
  }

  function move(pod: Pod, box: Box) {
    const { photo } = tray
    if (!photo) return
    // What a person said about a pod is worth keeping even if its ring moves.
    if (!pod.reading?.corrected) forget(pod.reading)
    send({ type: 'moved', key: pod.key, box })
    window.clearTimeout(waiting.current.get(pod.key))
    const timer = window.setTimeout(() => void read(photo, [{ ...pod, box }]), WAIT_WHILE_MOVING)
    waiting.current.set(pod.key, timer)
  }

  return {
    tray,
    isSample,
    open,
    add,
    move,
    select: (key: number | null) => send({ type: 'selected', key }),
    remove(key: number) {
      window.clearTimeout(waiting.current.get(key))
      forget(tray.pods.find((pod) => pod.key === key)?.reading)
      send({ type: 'removed', key })
    },
    retry() {
      const failed = tray.pods.filter((pod) => pod.problem)
      if (tray.photo) void read(tray.photo, failed)
    },
    async say(pod: Pod, stage: Stage | null) {
      if (pod.reading?.id == null) return
      send({ type: 'corrected', key: pod.key, reading: await correct(pod.reading.id, stage) })
    },
  }
}

export type TrayTools = ReturnType<typeof useTray>
