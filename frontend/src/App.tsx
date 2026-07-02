import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import './App.css'
import { generateExercise, getStatus, submitAttempt } from './api'
import type {
  AttemptResult,
  Difficulty,
  ExerciseType,
  MultipleChoiceExercise,
} from './types'

const DIFFICULTIES: { value: Difficulty; label: string }[] = [
  { value: 'easy', label: 'Easy' },
  { value: 'medium', label: 'Medium' },
  { value: 'hard', label: 'Hard' },
]

const EXERCISE_TYPES: { value: ExerciseType; label: string; supported: boolean }[] = [
  { value: 'multiple_choice', label: 'Multiple choice', supported: true },
  { value: 'fill_blank', label: 'Fill in the blank', supported: false },
  { value: 'rewrite_sentence', label: 'Rewrite sentence', supported: false },
  { value: 'free_text', label: 'Free text', supported: false },
]

function App() {
  const [difficulty, setDifficulty] = useState<Difficulty>('easy')
  const [exerciseType, setExerciseType] = useState<ExerciseType>('multiple_choice')
  const [exercise, setExercise] = useState<MultipleChoiceExercise | null>(null)
  const [selectedChoice, setSelectedChoice] = useState<string | null>(null)
  const [attemptResult, setAttemptResult] = useState<AttemptResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [stubMode, setStubMode] = useState(false)

  useEffect(() => {
    getStatus()
      .then((status) => setStubMode(status.stub_mode))
      .catch((err) => console.error('Failed to fetch status:', err))
  }, [])

  async function runGenerate() {
    setLoading(true)
    setError(null)
    setExercise(null)
    setSelectedChoice(null)
    setAttemptResult(null)

    try {
      setExercise(await generateExercise(difficulty, exerciseType))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong.')
    } finally {
      setLoading(false)
    }
  }

  function handleGenerateSubmit(event: FormEvent) {
    event.preventDefault()
    runGenerate()
  }

  async function handleSubmitAnswer() {
    if (!exercise || !selectedChoice) return

    setSubmitting(true)
    setError(null)

    try {
      setAttemptResult(await submitAttempt(exercise.id, selectedChoice))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong.')
    } finally {
      setSubmitting(false)
    }
  }

  function choiceClassName(choice: string): string {
    if (!attemptResult) {
      return `choice${choice === selectedChoice ? ' selected' : ''}`
    }
    if (choice === attemptResult.correct_answer) {
      return 'choice correct'
    }
    if (choice === selectedChoice) {
      return 'choice incorrect'
    }
    return 'choice'
  }

  return (
    <main className="app">
      {stubMode && <p className="stub-mode-badge">Stub mode</p>}
      <h1>Irregular Verbs Practice</h1>

      <form className="exercise-form" onSubmit={handleGenerateSubmit}>
        <label>
          Difficulty
          <select
            value={difficulty}
            onChange={(event) => setDifficulty(event.target.value as Difficulty)}
          >
            {DIFFICULTIES.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </label>

        <label>
          Exercise type
          <select
            value={exerciseType}
            onChange={(event) => setExerciseType(event.target.value as ExerciseType)}
          >
            {EXERCISE_TYPES.map((option) => (
              <option key={option.value} value={option.value} disabled={!option.supported}>
                {option.label}
                {option.supported ? '' : ' (coming soon)'}
              </option>
            ))}
          </select>
        </label>

        <button type="submit" disabled={loading}>
          {loading ? 'Generating…' : 'Generate exercise'}
        </button>
      </form>

      {error && <p className="error">{error}</p>}

      {exercise && (
        <section className="exercise">
          <p className="sentence">
            {exercise.sentence_pre}
            <span className="blank" />
            <span className="verb-hint"> ({exercise.base})</span>
            {exercise.sentence_post}
          </p>

          <div className="choices">
            {exercise.choices.map((choice) => (
              <button
                key={choice}
                type="button"
                className={choiceClassName(choice)}
                disabled={!!attemptResult}
                onClick={() => setSelectedChoice(choice)}
              >
                {choice}
              </button>
            ))}
          </div>

          {attemptResult ? (
            <>
              <p className={attemptResult.is_correct ? 'result correct' : 'result incorrect'}>
                {attemptResult.is_correct ? 'Correct!' : 'Not quite.'}
              </p>
              {attemptResult.feedback && <p className="feedback">{attemptResult.feedback}</p>}
              <button type="button" className="next-exercise" onClick={runGenerate}>
                Next exercise
              </button>
            </>
          ) : (
            <button
              type="button"
              className="submit-answer"
              disabled={!selectedChoice || submitting}
              onClick={handleSubmitAnswer}
            >
              {submitting ? 'Submitting…' : 'Submit answer'}
            </button>
          )}
        </section>
      )}
    </main>
  )
}

export default App
