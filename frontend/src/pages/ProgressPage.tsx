import { useEffect, useState } from 'react'
import { getProgress } from '../api'
import type { Progress, StatCell, StatRow } from '../types'

function formatCell(cell: StatCell): string {
  if (cell.attempts === 0) return '—'
  return `${cell.correct}/${cell.attempts} (${cell.success_rate}%)`
}

function formatTimestamp(timestamp: string): string {
  return new Date(timestamp).toLocaleString(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  })
}

function StatsTableRow({ row }: { row: StatRow }) {
  return (
    <tr>
      <td>{row.label}</td>
      <td>{formatCell(row.easy)}</td>
      <td>{formatCell(row.medium)}</td>
      <td>{formatCell(row.hard)}</td>
      <td>{formatCell(row.total)}</td>
    </tr>
  )
}

function StatsGroupHeader({ label }: { label: string }) {
  return (
    <tr>
      <th colSpan={5} className="stats-group-header">
        {label}
      </th>
    </tr>
  )
}

function ProgressPage() {
  const [progress, setProgress] = useState<Progress | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    getProgress()
      .then(setProgress)
      .catch((err) => setError(err instanceof Error ? err.message : 'Something went wrong.'))
  }, [])

  if (error) return <p className="error">{error}</p>
  if (!progress) return <p>Loading…</p>

  return (
    <>
      <h1>Progress</h1>

      <h2>Summary</h2>
      <table className="stats-table">
        <thead>
          <tr>
            <th></th>
            <th>Easy</th>
            <th>Medium</th>
            <th>Hard</th>
            <th>Any difficulty</th>
          </tr>
        </thead>
        <tbody>
          <StatsTableRow row={progress.stats.overall} />

          <StatsGroupHeader label="Summary by tense" />
          {progress.stats.by_tense.map((row) => (
            <StatsTableRow key={row.label} row={row} />
          ))}

          <StatsGroupHeader label="Summary by exercise type" />
          {progress.stats.by_exercise_type.map((row) => (
            <StatsTableRow key={row.label} row={row} />
          ))}
        </tbody>
      </table>

      <h2>Recent attempts</h2>
      {progress.recent_attempts.length === 0 ? (
        <p>No attempts yet.</p>
      ) : (
        <table className="attempts-table">
          <thead>
            <tr>
              <th>When</th>
              <th>Verb</th>
              <th>Tense</th>
              <th>Difficulty</th>
              <th>Exercise Type</th>
              <th>Answer</th>
              <th>Result</th>
            </tr>
          </thead>
          <tbody>
            {progress.recent_attempts.map((attempt) => (
              <tr key={attempt.id}>
                <td>{formatTimestamp(attempt.timestamp)}</td>
                <td>{attempt.base}</td>
                <td>{attempt.tense}</td>
                <td>{attempt.difficulty}</td>
                <td>{attempt.exercise_type}</td>
                <td>{attempt.answer}</td>
                <td className={attempt.is_correct ? 'result correct' : 'result incorrect'}>
                  {attempt.is_correct ? 'Correct' : 'Incorrect'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  )
}

export default ProgressPage
