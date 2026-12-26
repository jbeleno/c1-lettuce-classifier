import { percent } from '../shared/stages'
import type { Measures } from './measures'

export function Strangers({ rows }: { rows: Measures['strangers'] }) {
  return (
    <section>
      <h2>If the photo is not one of these pods</h2>
      <p>It should answer “not a lettuce pod”. The last column is the failure that matters: naming a stage and being sure.</p>
      <div className="scroll" role="region" aria-label="Photos of other things" tabIndex={0}>
        <table>
          <thead>
            <tr>
              <th scope="col">Photos of</th>
              <th scope="col">How many</th>
              <th scope="col">Says it is not a pod</th>
              <th scope="col">Sure of a stage</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.kind}>
                <td>{row.kind}</td>
                <td>{row.photos.toLocaleString('en')}</td>
                <td>{percent(row.refused)}</td>
                <td>{percent(row.sure_of_a_stage)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
