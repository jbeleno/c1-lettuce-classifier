import { useState } from 'react'
import { ANSWERS, describe, percent, STAGES, type Stage } from '../shared/stages'
import { grow } from './boxes'
import { PodCloseUp } from './PodCloseUp'
import type { Photo, Pod } from './trayState'
import type { TrayTools } from './useTray'

interface Props {
  photo: Photo
  pod: Pod
  number: number
  tools: TrayTools
}

export function PodPanel({ photo, pod, number, tools }: Props) {
  const [problem, setProblem] = useState<string | null>(null)
  const { reading } = pod
  const answer = reading && describe(reading.label)

  async function say(stage: string) {
    setProblem(null)
    try {
      await tools.say(pod, stage ? (stage as Stage) : null)
    } catch (cause) {
      setProblem(cause instanceof Error ? cause.message : 'It could not be saved')
    }
  }

  return (
    <section className="pod" aria-label={`Pod ${number}`}>
      <PodCloseUp photo={photo} box={pod.box} />
      <div className="pod-answer">
        <h2>{answer ? answer.name : pod.problem ? 'Not read' : 'Reading…'}</h2>
        {pod.problem && (
          <p role="alert">
            {pod.problem}{' '}
            <button type="button" className="link" onClick={tools.retry}>
              Try again
            </button>
          </p>
        )}
        {answer && reading && (
          <p>
            {answer.looksLike}{' '}
            {!reading.sure && <strong>The network is not sure: look at it yourself.</strong>}
          </p>
        )}
        {pod.marked && reading && (
          <p className="marked" data-agrees={pod.marked === reading.label}>
            {pod.marked === reading.label
              ? 'The people who labelled this tray said the same.'
              : `The people who labelled this tray said “${describe(pod.marked).name}”.`}
          </p>
        )}
      </div>
      {reading && (
        <ul className="chances" aria-label="How likely each stage is">
          {ANSWERS.map((key) => (
            <li key={key} data-stage={key} data-best={key === reading.label}>
              <span>{describe(key).name}</span>
              <span className="track">
                <span className="fill" style={{ width: `${reading.probabilities[key] * 100}%` }} />
              </span>
              <span className="number">{percent(reading.probabilities[key])}</span>
            </li>
          ))}
        </ul>
      )}
      <div className="pod-tools">
        {reading?.id != null && (
          <label>
            It really is
            <select value={reading.corrected ?? ''} onChange={(event) => void say(event.target.value)}>
              <option value="">what the network said</option>
              {STAGES.map(({ key, name }) => (
                <option key={key} value={key}>
                  {name}
                </option>
              ))}
            </select>
          </label>
        )}
        <span className="buttons">
          <button type="button" onClick={() => tools.move(pod, grow(pod.box, 1 / 1.15))} aria-label="Smaller frame">
            −
          </button>
          <button type="button" onClick={() => tools.move(pod, grow(pod.box, 1.15))} aria-label="Larger frame">
            +
          </button>
          <button type="button" onClick={() => tools.remove(pod.key)}>
            Remove
          </button>
        </span>
      </div>
      {problem && <p role="alert">{problem}</p>}
    </section>
  )
}
