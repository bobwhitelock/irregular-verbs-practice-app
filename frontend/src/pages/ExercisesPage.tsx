import { useEffect, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { generateExercise, submitAttempt } from '../api'
import type {
  AttemptResult,
  Difficulty,
  ExerciseType,
  MultipleChoiceExercise,
} from '../types'

const VALID_DIFFICULTIES: Difficulty[] = ['easy', 'medium', 'hard']
const VALID_EXERCISE_TYPES: ExerciseType[] = [
  'fill_blank',
  'rewrite_sentence',
  'multiple_choice',
  'free_text',
]

function ExercisesPage() {
  const [searchParams] = useSearchParams()
  const difficultyParam = searchParams.get('difficulty')
  const exerciseTypeParam = searchParams.get('exercise_type')

  const difficulty = VALID_DIFFICULTIES.includes(difficultyParam as Difficulty)
    ? (difficultyParam as Difficulty)
    : null
  const exerciseType = VALID_EXERCISE_TYPES.includes(exerciseTypeParam as ExerciseType)
    ? (exerciseTypeParam as ExerciseType)
    : null

  const [exercise, setExercise] = useState<MultipleChoiceExercise | null>(null)
  const [selectedChoice, setSelectedChoice] = useState<string | null>(null)
  const [attemptResult, setAttemptResult] = useState<AttemptResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function runGenerate() {
    if (!difficulty || !exerciseType) return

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

  // Generate the first exercise whenever the settings in the URL change. The
  // ref guards against StrictMode's dev-mode double-invoke firing this twice
  // per navigation, which would otherwise double real (paid, rate-limited)
  // LLM calls - refs survive StrictMode's simulated remount, so the second
  // invocation for the same key is detected and skipped.
  const generatedKeyRef = useRef<string | null>(null)
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => {
    const key = `${difficulty}:${exerciseType}`
    if (generatedKeyRef.current === key) return
    generatedKeyRef.current = key
    runGenerate()
  }, [difficulty, exerciseType])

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

  if (!difficulty || !exerciseType) {
    return (
      <>
        <p className="error">Missing or invalid difficulty/exercise type.</p>
        <Link to="/">Choose settings</Link>
      </>
    )
  }

  return (
    <>
      <div className="practice-header">
        <Link to="/">Change settings</Link>
      </div>

      {error && <p className="error">{error}</p>}

      {loading && !exercise && <p>Generating…</p>}

      {exercise && (
        <section className="exercise">
          <p className="sentence">
            {exercise.sentence_pre}
            <span className="blank" />
            <span className="verb-hint">({exercise.base})</span>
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
    </>
  )
}

export default ExercisesPage
