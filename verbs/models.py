from django.db import models


class Verb(models.Model):
    class Rarity(models.TextChoices):
        COMMON = "common", "Common"
        UNCOMMON = "uncommon", "Uncommon"
        RARE = "rare", "Rare"

    base = models.CharField(max_length=255)
    rarity = models.CharField(max_length=20, choices=Rarity.choices)


class VerbForm(models.Model):
    class Type(models.TextChoices):
        PAST_SIMPLE = "past_simple", "Past simple"
        PAST_PARTICIPLE = "past_participle", "Past participle"
        THIRD_PERSON_SINGULAR = "third_person_singular", "Third person singular"
        GERUND = "gerund", "Gerund"

    verb = models.ForeignKey(Verb, on_delete=models.CASCADE, related_name="forms")
    type = models.CharField(max_length=30, choices=Type.choices)


class VerbFormVariant(models.Model):
    verb_form = models.ForeignKey(
        VerbForm, on_delete=models.CASCADE, related_name="variants"
    )
    value = models.CharField(max_length=255)


class Exercise(models.Model):
    class Difficulty(models.TextChoices):
        EASY = "easy", "Easy"
        MEDIUM = "medium", "Medium"
        HARD = "hard", "Hard"

    class ExerciseType(models.TextChoices):
        FILL_BLANK = "fill_blank", "Fill in the blank"
        REWRITE_SENTENCE = "rewrite_sentence", "Rewrite sentence"
        MULTIPLE_CHOICE = "multiple_choice", "Multiple choice"
        FREE_TEXT = "free_text", "Free text"

    verb_form = models.ForeignKey(
        VerbForm, on_delete=models.CASCADE, related_name="exercises"
    )
    difficulty = models.CharField(max_length=10, choices=Difficulty.choices)
    # Discriminator identifying which concrete subtype table this exercise's
    # data lives in, since multi-table inheritance doesn't track this for us.
    exercise_type = models.CharField(max_length=20, choices=ExerciseType.choices)

    def save(self, *args, **kwargs):
        if type(self) is Exercise:
            raise TypeError(
                "Exercise must not be saved directly; use a concrete subclass"
            )
        # Set automatically from the concrete subclass, rather than trusting
        # callers to pass a matching exercise_type, so the two can't drift
        # out of sync.
        self.exercise_type = self.exercise_type_value
        super().save(*args, **kwargs)


class MultipleChoiceExercise(Exercise):
    exercise_type_value = Exercise.ExerciseType.MULTIPLE_CHOICE

    correct_choice = models.ForeignKey(
        VerbFormVariant,
        on_delete=models.CASCADE,
        related_name="multiple_choice_exercises",
    )
    sentence_pre = models.CharField(max_length=255)
    sentence_post = models.CharField(max_length=255)
    incorrect_choice_1 = models.CharField(max_length=255)
    incorrect_choice_2 = models.CharField(max_length=255)
    incorrect_choice_3 = models.CharField(max_length=255)


class ExerciseAttempt(models.Model):
    exercise = models.ForeignKey(
        Exercise, on_delete=models.CASCADE, related_name="attempts"
    )
    answer = models.CharField(max_length=255)
    is_correct = models.BooleanField()
    # Only present when the attempt was incorrect.
    ai_feedback = models.TextField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
