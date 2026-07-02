from .models import Exercise, ExerciseAttempt, VerbForm

DIFFICULTY_COLUMNS = [
    Exercise.Difficulty.EASY,
    Exercise.Difficulty.MEDIUM,
    Exercise.Difficulty.HARD,
]


def get_recent_attempts(limit=10):
    return list(
        ExerciseAttempt.objects.select_related("exercise__verb_form__verb").order_by(
            "-timestamp"
        )[:limit]
    )


def compute_stats():
    attempts = list(
        ExerciseAttempt.objects.select_related("exercise", "exercise__verb_form")
    )

    return {
        "overall": _stat_row("Overall", attempts),
        "by_tense": [
            _stat_row(label, [a for a in attempts if a.exercise.verb_form.type == value])
            for value, label in VerbForm.Type.choices
        ],
        "by_exercise_type": [
            _stat_row(
                Exercise.ExerciseType.MULTIPLE_CHOICE.label,
                [
                    a
                    for a in attempts
                    if a.exercise.exercise_type == Exercise.ExerciseType.MULTIPLE_CHOICE
                ],
            )
        ],
    }


def _stat_row(label, attempts):
    row = {"label": label, "total": _stat_cell(attempts)}
    for difficulty in DIFFICULTY_COLUMNS:
        row[difficulty.value] = _stat_cell(
            [a for a in attempts if a.exercise.difficulty == difficulty]
        )
    return row


def _stat_cell(attempts):
    total = len(attempts)
    correct = sum(1 for a in attempts if a.is_correct)
    success_rate = round(correct / total * 100, 1) if total else None
    return {"attempts": total, "correct": correct, "success_rate": success_rate}
