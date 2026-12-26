import { describe } from '../shared/stages'
import type { Pod } from './trayState'

/** The number of the stage of a ring. It is not inside the ring, so that no other ring crosses it out. */
export function PodMark({ pod, onSelect }: { pod: Pod; onSelect: () => void }) {
  const { box, reading, problem } = pod
  if (!reading && !problem) return null
  return (
    <span
      className="mark"
      aria-hidden
      data-stage={reading?.label}
      data-state={problem ? 'failed' : undefined}
      style={{ left: `${(box.x - box.width / 2) * 100}%`, top: `${(box.y - box.height / 2) * 100}%` }}
      onClick={(event) => {
        event.stopPropagation()
        onSelect()
      }}
    >
      {problem || !reading ? '!' : describe(reading.label).mark}
    </span>
  )
}
