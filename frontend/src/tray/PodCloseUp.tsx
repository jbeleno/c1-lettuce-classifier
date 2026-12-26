import type { Box } from './boxes'
import type { Photo } from './trayState'

/** The part of the photo that the network looks at. */
export function PodCloseUp({ photo, box }: { photo: Photo; box: Box }) {
  const shape = (box.width * photo.width) / (box.height * photo.height)
  const place = (centre: number, size: number) => (size >= 1 ? 50 : ((centre - size / 2) / (1 - size)) * 100)
  return (
    <div
      className="close-up"
      role="img"
      aria-label="Close-up of the pod"
      style={{
        aspectRatio: shape,
        backgroundImage: `url("${photo.url}")`,
        backgroundSize: `${100 / box.width}% ${100 / box.height}%`,
        backgroundPosition: `${place(box.x, box.width)}% ${place(box.y, box.height)}%`,
      }}
    />
  )
}
