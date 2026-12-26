import { useEffect, useState } from 'react'
import { correct, getHistory, type HistoryRow } from '../shared/api'
import { ANSWERS, describe, type Answer, type Stage } from '../shared/stages'
import { HistoryTable } from './HistoryTable'

const PAGE = 50

export function HistoryPage() {
  const [label, setLabel] = useState<Answer | ''>('')
  const [rows, setRows] = useState<HistoryRow[] | null>(null)
  const [more, setMore] = useState(false)
  const [problem, setProblem] = useState<string | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let current = true
    getHistory(label)
      .then((found) => {
        if (!current) return
        setRows(found)
        setMore(found.length === PAGE)
        setProblem(null)
      })
      .catch((cause: Error) => current && setProblem(cause.message))
    return () => {
      current = false
    }
  }, [label, attempt])

  async function loadMore() {
    if (!rows?.length) return
    try {
      const older = await getHistory(label, rows[rows.length - 1].id)
      setRows([...rows, ...older])
      setMore(older.length === PAGE)
    } catch (cause) {
      setProblem((cause as Error).message)
    }
  }

  async function say(row: HistoryRow, stage: Stage | null) {
    try {
      const { corrected } = await correct(row.id, stage)
      setRows((before) => before?.map((one) => (one.id === row.id ? { ...one, corrected } : one)) ?? null)
    } catch (cause) {
      setProblem((cause as Error).message)
    }
  }

  const query = label ? `?label=${label}` : ''
  return (
    <main className="page">
      <header>
        <h1>History</h1>
        <p>
          Every pod read from your own photos. The photos are not kept: only their name, their fingerprint and where the
          pod was.
        </p>
      </header>
      <div className="filters">
        <label>
          Stage
          <select value={label} onChange={(event) => setLabel(event.target.value as Answer | '')}>
            <option value="">All</option>
            {ANSWERS.map((key) => (
              <option key={key} value={key}>
                {describe(key).name}
              </option>
            ))}
          </select>
        </label>
        <a className="button" href={`/api/history.csv${query}`} download>
          Download as CSV
        </a>
      </div>
      {problem && (
        <p role="alert" className="alert">
          {problem}{' '}
          <button type="button" className="link" onClick={() => setAttempt(attempt + 1)}>
            Try again
          </button>
        </p>
      )}
      {!rows && !problem && <p className="hint">Loading…</p>}
      {rows?.length === 0 && (
        <p className="hint">
          {label ? 'No pod was read as that stage.' : 'Nothing yet. Use your own photo in the Tray tab to start.'}
        </p>
      )}
      {rows && rows.length > 0 && <HistoryTable rows={rows} onCorrect={(row, stage) => void say(row, stage)} />}
      {more && (
        <button type="button" onClick={() => void loadMore()}>
          Show older ones
        </button>
      )}
    </main>
  )
}
