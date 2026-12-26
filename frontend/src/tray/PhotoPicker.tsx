import type { Sample } from './samples'

interface Props {
  samples: Sample[]
  current: string | undefined
  onSample: (sample: Sample) => void
  onFile: (file: Blob) => void
  onCamera: () => void
}

export function PhotoPicker({ samples, current, onSample, onFile, onCamera }: Props) {
  return (
    <div className="picker">
      <ul aria-label="Sample trays">
        {samples.map((sample) => (
          <li key={sample.file}>
            <button
              type="button"
              className="thumb"
              aria-pressed={current === `/samples/${sample.file}`}
              onClick={() => onSample(sample)}
            >
              <img src={`/samples/${sample.file}`} alt="" />
              <span>{sample.name}</span>
            </button>
          </li>
        ))}
      </ul>
      <div className="buttons">
        <label className="button main">
          Use your own photo
          <input
            type="file"
            accept="image/*"
            onChange={(event) => {
              const file = event.target.files?.[0]
              event.target.value = ''
              if (file) onFile(file)
            }}
          />
        </label>
        <button type="button" onClick={onCamera}>
          Open the camera
        </button>
      </div>
    </div>
  )
}
