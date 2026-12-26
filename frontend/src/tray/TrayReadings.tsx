import { PodPanel } from './PodPanel'
import { TraySummary } from './TraySummary'
import type { TrayTools } from './useTray'

interface Props {
  tools: TrayTools
  ringSize: number
  onRingSize: (size: number) => void
}

/** What was read on the tray of the photo and, if it is yours, how to mark more pods. */
export function TrayReadings({ tools, ringSize, onRingSize }: Props) {
  const { photo, pods, selected } = tools.tray
  const position = pods.findIndex((pod) => pod.key === selected)
  return (
    <>
      <TraySummary pods={pods} />
      {photo && position >= 0 ? (
        <PodPanel key={pods[position].key} photo={photo} pod={pods[position]} number={position + 1} tools={tools} />
      ) : (
        <p className="hint">{pods.length > 0 ? 'Tap a ring to see that pod up close.' : 'No pods marked yet.'}</p>
      )}
      {photo && !tools.isSample && (
        <div className="marking">
          <label>
            Size of a new ring
            <input
              type="range"
              min={0.05}
              max={0.6}
              step={0.01}
              value={ringSize}
              onChange={(event) => onRingSize(Number(event.target.value))}
            />
          </label>
          <button type="button" onClick={() => tools.add({ x: 0.5, y: 0.5, width: ringSize, height: ringSize })}>
            Add a ring in the middle
          </button>
        </div>
      )}
    </>
  )
}
