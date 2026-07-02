export type Difficulty = 'easy' | 'medium' | 'hard'

export type ExerciseType =
  | 'fill_blank'
  | 'rewrite_sentence'
  | 'multiple_choice'
  | 'free_text'

export interface MultipleChoiceExercise {
  id: number
  difficulty: Difficulty
  exercise_type: ExerciseType
  sentence_pre: string
  sentence_post: string
  base: string
  choices: string[]
}

export interface AttemptResult {
  is_correct: boolean
  correct_answer: string
  feedback: string | null
}

export interface Status {
  stub_mode: boolean
}

export interface RecentAttempt {
  id: number
  timestamp: string
  base: string
  tense: string
  difficulty: string
  exercise_type: string
  answer: string
  is_correct: boolean
}

export interface StatCell {
  attempts: number
  correct: number
  success_rate: number | null
}

export interface StatRow {
  label: string
  easy: StatCell
  medium: StatCell
  hard: StatCell
  total: StatCell
}

export interface Stats {
  overall: StatRow
  by_tense: StatRow[]
  by_exercise_type: StatRow[]
}

export interface Progress {
  recent_attempts: RecentAttempt[]
  stats: Stats
}
