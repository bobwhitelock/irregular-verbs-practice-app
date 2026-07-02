import type {
  AttemptResult,
  Difficulty,
  ExerciseType,
  MultipleChoiceExercise,
  Progress,
  Status,
} from './types'

async function getJSON<T>(url: string): Promise<T> {
  const response = await fetch(url)
  if (!response.ok) {
    throw new Error(`Request failed with status ${response.status}`)
  }
  return response.json()
}

async function postJSON<T>(url: string, body: unknown): Promise<T> {
  const response = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })

  if (!response.ok) {
    const errorBody = await response.json().catch(() => null)
    throw new Error(errorBody?.detail ?? `Request failed with status ${response.status}`)
  }

  return response.json()
}

export function getStatus(): Promise<Status> {
  return getJSON('/api/status')
}

export function generateExercise(
  difficulty: Difficulty,
  exerciseType: ExerciseType,
): Promise<MultipleChoiceExercise> {
  return postJSON('/api/session', { difficulty, exercise_type: exerciseType })
}

export function submitAttempt(exerciseId: number, answer: string): Promise<AttemptResult> {
  return postJSON('/api/attempt', { exercise_id: exerciseId, answer })
}

export function getProgress(): Promise<Progress> {
  return getJSON('/api/progress')
}
