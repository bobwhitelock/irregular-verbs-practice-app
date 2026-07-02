import { useState } from 'react'
import type { FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import type { Difficulty, ExerciseType } from '../types'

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

function SetupPage() {
  const [difficulty, setDifficulty] = useState<Difficulty>('easy')
  const [exerciseType, setExerciseType] = useState<ExerciseType>('multiple_choice')
  const navigate = useNavigate()

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    navigate(`/exercises?difficulty=${difficulty}&exercise_type=${exerciseType}`)
  }

  return (
    <>
      <h1>Irregular Verbs Practice</h1>

      <form className="exercise-form" onSubmit={handleSubmit}>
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

        <button type="submit">Start practicing</button>
      </form>
    </>
  )
}

export default SetupPage
