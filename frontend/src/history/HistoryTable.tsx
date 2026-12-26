import type { HistoryRow } from '../shared/api'
import { describe, percent, STAGES, type Stage } from '../shared/stages'

interface Props {
  rows: HistoryRow[]
  onCorrect: (row: HistoryRow, stage: Stage | null) => void
}

const moment = new Intl.DateTimeFormat('en-GB', { dateStyle: 'medium', timeStyle: 'short' })

export function HistoryTable({ rows, onCorrect }: Props) {
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            <th scope="col">Read as</th>
            <th scope="col">Confidence</th>
            <th scope="col">It really was</th>
            <th scope="col">Photo</th>
            <th scope="col">When</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.id}>
              <td data-stage={row.label}>
                <span className="mark">{describe(row.label).mark}</span> {describe(row.label).name}
              </td>
              <td>
                {percent(row.confidence)}
                {!row.sure && <span className="tag">not sure</span>}
              </td>
              <td>
                <select
                  aria-label={`What pod ${row.id} really was`}
                  value={row.corrected ?? ''}
                  onChange={(event) => onCorrect(row, (event.target.value || null) as Stage | null)}
                >
                  <option value="">—</option>
                  {STAGES.map(({ key, name }) => (
                    <option key={key} value={key}>
                      {name}
                    </option>
                  ))}
                </select>
              </td>
              <td className="file">{row.image_filename ?? 'unnamed'}</td>
              <td>
                <time dateTime={row.created_at}>{moment.format(new Date(row.created_at))}</time>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
