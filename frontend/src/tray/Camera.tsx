import { useEffect, useRef, useState } from 'react'

interface Props {
  onPhoto: (photo: Blob) => void
  onClose: () => void
}

/** Asks for the camera only while it is open, and lets go of it on closing. */
export function Camera({ onPhoto, onClose }: Props) {
  const video = useRef<HTMLVideoElement>(null)
  const [ready, setReady] = useState(false)
  const [problem, setProblem] = useState<string | null>(null)

  useEffect(() => {
    let stream: MediaStream | null = null
    let closed = false
    const wanted = { video: { facingMode: 'environment', width: { ideal: 1920 } }, audio: false }
    navigator.mediaDevices
      .getUserMedia(wanted)
      .then((given) => {
        stream = given
        if (closed) return given.getTracks().forEach((track) => track.stop())
        if (video.current) video.current.srcObject = given
      })
      .catch(() => setProblem('The browser did not give access to a camera.'))
    return () => {
      closed = true
      stream?.getTracks().forEach((track) => track.stop())
    }
  }, [])

  function take() {
    const from = video.current
    if (!from) return
    const canvas = document.createElement('canvas')
    canvas.width = from.videoWidth
    canvas.height = from.videoHeight
    canvas.getContext('2d')?.drawImage(from, 0, 0)
    canvas.toBlob((photo) => photo && onPhoto(photo), 'image/jpeg', 0.92)
  }

  return (
    <div className="camera">
      {problem ? (
        <p role="alert">{problem}</p>
      ) : (
        <video ref={video} autoPlay playsInline muted onLoadedData={() => setReady(true)} />
      )}
      <div className="buttons">
        <button type="button" className="main" disabled={!ready} onClick={take}>
          Take the photo
        </button>
        <button type="button" onClick={onClose}>
          Close the camera
        </button>
      </div>
    </div>
  )
}
