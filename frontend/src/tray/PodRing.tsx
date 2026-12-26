import { useRef, type KeyboardEvent, type PointerEvent } from 'react'
import { describe, percent } from '../shared/stages'
import { keepInside, withKey, type Box } from './boxes'
import type { Pod } from './trayState'

interface Props {
  pod: Pod
  number: number
  selected: boolean
  onSelect: () => void
  onMove: (box: Box) => void
  onRemove: () => void
}

const STILL = 4

function sentence({ reading, problem }: Pod): string {
  if (problem) return 'could not be read'
  if (!reading) return 'being read'
  const answer = `${describe(reading.label).name}, ${percent(reading.confidence)}`
  return reading.sure ? answer : `${answer}, not sure`
}

export function PodRing({ pod, number, selected, onSelect, onMove, onRemove }: Props) {
  const drag = useRef<{ x: number; y: number; box: Box; moved: boolean } | null>(null)
  const { box, reading, problem } = pod

  function start(event: PointerEvent<HTMLButtonElement>) {
    event.currentTarget.setPointerCapture(event.pointerId)
    drag.current = { x: event.clientX, y: event.clientY, box, moved: false }
  }

  function move(event: PointerEvent<HTMLButtonElement>) {
    const from = drag.current
    const photo = event.currentTarget.parentElement?.getBoundingClientRect()
    if (!from || !photo) return
    const [dx, dy] = [event.clientX - from.x, event.clientY - from.y]
    if (!from.moved && Math.hypot(dx, dy) < STILL) return
    from.moved = true
    onMove(keepInside({ ...from.box, x: from.box.x + dx / photo.width, y: from.box.y + dy / photo.height }))
  }

  function press(event: KeyboardEvent) {
    if (event.key === 'Delete' || event.key === 'Backspace') return onRemove()
    const next = withKey(box, event.key)
    if (!next) return
    event.preventDefault()
    onMove(next)
  }

  const state = problem ? 'failed' : reading ? (reading.sure ? 'sure' : 'unsure') : 'waiting'
  return (
    <button
      type="button"
      className="ring"
      data-state={state}
      data-stage={reading?.label}
      aria-pressed={selected}
      aria-label={`Pod ${number}: ${sentence(pod)}`}
      style={{
        left: `${(box.x - box.width / 2) * 100}%`,
        top: `${(box.y - box.height / 2) * 100}%`,
        width: `${box.width * 100}%`,
        height: `${box.height * 100}%`,
        // A small ring stays within reach when a large one covers it.
        zIndex: Math.round(1000 * (1 - box.width * box.height)),
      }}
      onClick={(event) => {
        event.stopPropagation()
        onSelect()
      }}
      onPointerDown={start}
      onPointerMove={move}
      onPointerUp={() => (drag.current = null)}
      onPointerCancel={() => (drag.current = null)}
      onKeyDown={press}
    >
      <span className="mark" aria-hidden>
        {problem ? '!' : reading ? describe(reading.label).mark : ''}
      </span>
    </button>
  )
}
