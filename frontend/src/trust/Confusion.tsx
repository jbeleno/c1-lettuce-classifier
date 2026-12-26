import { ANSWERS, describe, percent } from '../shared/stages'
import type { Measures } from './measures'

export function Confusion({ rows, stages }: { rows: Measures['confusion']; stages: Measures['stages'] }) {
  return (
    <section>
      <h2>What it mixes up</h2>
      <p>Each row is what people said the pod was; each column, what the network answered.</p>
      <div className="scroll">
        <table className="confusion">
          <thead>
            <tr>
              <th scope="col">Really</th>
              {ANSWERS.map((key) => (
                <th key={key} scope="col">
                  {describe(key).name}
                </th>
              ))}
              <th scope="col">Pods</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(({ stage, answers }, i) => {
              const { pods } = stages[i]
              return (
                <tr key={stage}>
                  <th scope="row">{describe(stage).name}</th>
                  {ANSWERS.map((key) => {
                    const share = answers[key] / pods
                    const strength = Math.round(share * 85)
                    return (
                      <td
                        key={key}
                        style={{
                          background: `color-mix(in srgb, var(--main) ${strength}%, var(--card))`,
                          color: strength > 45 ? '#fff' : undefined,
                        }}
                      >
                        {percent(share)}
                      </td>
                    )
                  })}
                  <td>{pods.toLocaleString('en')}</td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </section>
  )
}
