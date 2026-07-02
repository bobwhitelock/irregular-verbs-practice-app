from datetime import datetime

from ninja import Router, Schema

from ..progress import compute_stats, get_recent_attempts

router = Router()


class RecentAttemptOut(Schema):
    id: int
    timestamp: datetime
    base: str
    tense: str
    difficulty: str
    exercise_type: str
    answer: str
    is_correct: bool

    @staticmethod
    def resolve_base(obj):
        return obj.exercise.verb_form.verb.base

    @staticmethod
    def resolve_tense(obj):
        return obj.exercise.verb_form.get_type_display()

    @staticmethod
    def resolve_difficulty(obj):
        return obj.exercise.get_difficulty_display()

    @staticmethod
    def resolve_exercise_type(obj):
        return obj.exercise.get_exercise_type_display()


class StatCellOut(Schema):
    attempts: int
    correct: int
    success_rate: float | None


class StatRowOut(Schema):
    label: str
    easy: StatCellOut
    medium: StatCellOut
    hard: StatCellOut
    total: StatCellOut


class StatsOut(Schema):
    overall: StatRowOut
    by_tense: list[StatRowOut]
    by_exercise_type: list[StatRowOut]


class ProgressOut(Schema):
    recent_attempts: list[RecentAttemptOut]
    stats: StatsOut


@router.get("/progress", response=ProgressOut)
def get_progress(request):
    return {
        "recent_attempts": get_recent_attempts(),
        "stats": compute_stats(),
    }
