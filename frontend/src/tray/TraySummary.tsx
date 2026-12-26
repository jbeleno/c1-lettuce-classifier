import { STAGES } from '../shared/stages'
import type { Pod } from './trayState'

/** How many pods are at each stage. It is also the key to the colours of the rings. */
export function TraySummary({ pods }: { pods: Pod[] }) {
  const answers = pods.flatMap(({ reading }) => (reading ? [reading.corrected ?? reading.label] : []))
  const unsure = pods.filter(({ reading }) => reading && !reading.sure && !reading.corrected).length
  const strangers = answers.filter((answer) => answer === 'something_else').length
  const most = Math.max(1, ...STAGES.map(({ key }) => answers.filter((answer) => answer === key).length))
  return (
    <section className="summary" aria-label="Pods at each stage" aria-live="polite">
      <ol>
        {STAGES.map(({ key, name, looksLike }, i) => {
          const count = answers.filter((answer) => answer === key).length
          return (
            <li key={key} data-stage={key} title={looksLike}>
              <span className="mark">{i + 1}</span>
              <span className="stage-name">{name}</span>
              <span className="track">
                <span className="fill" style={{ width: `${(count / most) * 100}%` }} />
              </span>
              <strong>{count}</strong>
            </li>
          )
        })}
      </ol>
      {unsure > 0 && (
        <p className="note">
          <span className="dashed" aria-hidden /> {unsure} with a dashed ring: look at {unsure === 1 ? 'it' : 'them'}{' '}
          yourself.
        </p>
      )}
      {strangers > 0 && <p className="note">{strangers} with a “?”: no lettuce pod was recognised there.</p>}
    </section>
  )
}
