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
