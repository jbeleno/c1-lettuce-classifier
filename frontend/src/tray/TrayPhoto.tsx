import type { MouseEvent } from 'react'
import { squareAt } from './boxes'
import { PodMark } from './PodMark'
import { PodRing } from './PodRing'
import type { TrayTools } from './useTray'

interface Props {
  tools: TrayTools
  podSize: number
}

export function TrayPhoto({ tools, podSize }: Props) {
  const { photo, pods, selected } = tools.tray
  if (!photo) return <div className="photo photo-empty" aria-hidden />

  function mark(event: MouseEvent<HTMLDivElement>) {
    if (!photo) return
    const area = event.currentTarget.getBoundingClientRect()
    const x = (event.clientX - area.left) / area.width
    const y = (event.clientY - area.top) / area.height
    tools.add(squareAt(x, y, podSize, photo))
  }

  return (
    <div className="photo" style={{ aspectRatio: `${photo.width} / ${photo.height}` }} onClick={mark}>
      <img src={photo.url} alt="Tray of lettuces seen from above" draggable={false} />
      {pods.map((pod, i) => (
        <PodRing
          key={pod.key}
          pod={pod}
          number={i + 1}
          selected={pod.key === selected}
          onSelect={() => tools.select(pod.key)}
          onMove={(box) => tools.move(pod, box)}
          onRemove={() => tools.remove(pod.key)}
        />
      ))}
      {pods.map((pod) => (
        <PodMark key={pod.key} pod={pod} onSelect={() => tools.select(pod.key)} />
      ))}
    </div>
  )
}
