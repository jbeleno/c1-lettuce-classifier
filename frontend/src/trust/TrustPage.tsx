import { useEffect, useState } from 'react'
import { getMeasures } from '../shared/api'
import { percent } from '../shared/stages'
import { Calibration } from './Calibration'
import { Confusion } from './Confusion'
import type { Measures } from './measures'
import { Strangers } from './Strangers'

const exact = (share: number) => `${(share * 100).toFixed(1)}\u00a0%`

export function TrustPage() {
  const [measures, setMeasures] = useState<Measures | null>(null)
  const [problem, setProblem] = useState<string | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    getMeasures<Measures>()
      .then((found) => {
        setMeasures(found)
        setProblem(null)
      })
      .catch((cause: Error) => setProblem(cause.message))
  }, [attempt])

  if (problem) {
    return (
      <main className="page">
        <p role="alert" className="alert">
          {problem}{' '}
          <button type="button" className="link" onClick={() => setAttempt(attempt + 1)}>
            Try again
          </button>
        </p>
      </main>
    )
  }
  if (!measures) return <main className="page hint">Loading…</main>

  const { accuracy, sure, data, same_devices: same } = measures
  return (
    <main className="page">
      <header>
        <h1>
          Right on {percent(accuracy.value)} of the pods, and on {percent(sure.right)} when it says it is sure
        </h1>
        <p>
          Measured on {data.pods.toLocaleString('en')} pods from {data.devices} growing machines. Each machine was read by
          a network that had never seen a photo from it. With other machines of the same kind, the first figure would land between{' '}
          {percent(accuracy.low)} and {percent(accuracy.high)}.
        </p>
      </header>

      <section>
        <h2>Is a network worth it?</h2>
        <table>
          <thead>
            <tr>
              <th scope="col">Way to answer</th>
              <th scope="col">Right</th>
              <th scope="col">Average over stages (F1)</th>
            </tr>
          </thead>
          <tbody>
            {measures.rows.map((row) => (
              <tr key={row.model}>
                <td>{row.model}</td>
                <td>{exact(row.test_accuracy)}</td>
                <td>{row.macro_f1.toFixed(2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="note">
          If photos of the same machine are allowed on both sides, this same network seems to be right on{' '}
          {exact(same.accuracy)}. That is how the course version was measured.
        </p>
      </section>

      <Confusion rows={measures.confusion} stages={measures.stages} />
      <Calibration bins={measures.calibration} sure={sure} from={measures.model.sure_from} />
      <Strangers rows={measures.strangers} />
    </main>
  )
}
