import { useEffect, useRef, useState, type DragEvent } from 'react'
import { Camera } from './Camera'
import { openPhoto } from './openPhoto'
import { PhotoPicker } from './PhotoPicker'
import { PodPanel } from './PodPanel'
import { listSamples, openSample } from './samples'
import { TrayPhoto } from './TrayPhoto'
import { TraySummary } from './TraySummary'
import type { TrayTools } from './useTray'

const USUAL_SIZE = 0.16

export function TrayPage({ tools }: { tools: TrayTools }) {
  const [samples, setSamples] = useState<Awaited<ReturnType<typeof listSamples>> | null>(null)
  const [podSize, setPodSize] = useState(USUAL_SIZE)
  const [camera, setCamera] = useState(false)
  const [problem, setProblem] = useState<string | null>(null)
  const { photo, pods, selected } = tools.tray
  const latest = useRef(0)

  /** Opens what was asked for last, even if something asked for before takes longer to load. */
  async function show(load: () => Promise<Parameters<typeof tools.open> | null>) {
    const turn = ++latest.current
    setProblem(null)
    try {
      const found = await load()
      if (found && turn === latest.current) tools.open(...found)
    } catch (cause) {
      if (turn === latest.current) setProblem(cause instanceof Error ? cause.message : 'Something went wrong')
    }
  }

  function showFile(file: Blob) {
    setCamera(false)
    void show(async () => [await openPhoto(file)])
  }

  const started = useRef(false)
  useEffect(() => {
    if (started.current) return
    started.current = true
    void show(async () => {
      const found = await listSamples()
      setSamples(found)
      return photo ? null : openSample(found.trays[0], found.credit)
    })
  })

  function drop(event: DragEvent) {
    event.preventDefault()
    const file = event.dataTransfer.files[0]
    if (file) showFile(file)
  }

  const position = pods.findIndex((pod) => pod.key === selected)
  const failed = pods.find((pod) => pod.problem)
  return (
    <main className="tray" onDragOver={(event) => event.preventDefault()} onDrop={drop}>
      <div className="stage">
        {camera ? <Camera onPhoto={showFile} onClose={() => setCamera(false)} /> : <TrayPhoto tools={tools} podSize={podSize} />}
        {photo?.credit && !camera && (
          <p className="credit">
            Photo: <a href={photo.credit.link}>{photo.credit.text}</a>
          </p>
        )}
      </div>
      <div className="side">
        <header>
          <h1>Which lettuces are ready?</h1>
          <p>
            {tools.isSample
              ? 'Every ring is a pod, read by a small neural network on this computer. It never saw this tray while it learned.'
              : 'Tap each pod on the photo to read it. Drag a ring to centre it.'}
          </p>
        </header>
        {(problem ?? (position < 0 && failed?.problem)) && (
          <p role="alert" className="alert">
            {problem ?? failed?.problem}{' '}
            {!problem && (
              <button type="button" className="link" onClick={tools.retry}>
                Try again
              </button>
            )}
          </p>
        )}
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
                value={podSize}
                onChange={(event) => setPodSize(Number(event.target.value))}
              />
            </label>
            <button type="button" onClick={() => tools.add({ x: 0.5, y: 0.5, width: podSize, height: podSize })}>
              Add a ring in the middle
            </button>
          </div>
        )}
        <PhotoPicker
          samples={samples?.trays ?? []}
          current={photo?.url}
          onSample={(sample) => {
            setCamera(false)
            void show(() => openSample(sample, samples?.credit))
          }}
          onFile={showFile}
          onCamera={() => setCamera(true)}
        />
      </div>
    </main>
  )
}
