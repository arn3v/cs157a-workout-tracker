"""Personal-record (PR) evaluation and history tracking service.

PR definition per (UserID, ExerciseID):
  A logged set achieves a new PR when no prior PR exists for that pair, when
  Weight > best Weight, or when Weight == best Weight and Reps > best Reps.
Every qualifying milestone is appended to PersonalRecords to preserve PR history.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from lib import queries


def is_new_pr(
    candidate_weight: Decimal, candidate_reps: int, current_best: dict | None
) -> bool:
    """Return True if (candidate_weight, candidate_reps) strictly beats current_best."""
    if current_best is None:
        return True

    best_weight = Decimal(str(current_best["Weight"]))
    best_reps = int(current_best["Reps"])

    if candidate_weight > best_weight:
        return True
    if candidate_weight == best_weight and candidate_reps > best_reps:
        return True
    return False


def evaluate_and_record_pr(
    cursor,
    user_id: int,
    exercise_id: int,
    weight: Decimal,
    reps: int,
    date_achieved: date,
) -> dict | None:
    """Evaluate a set inside an active transaction cursor and insert a PR if earned."""
    cursor.execute(queries.SELECT_CURRENT_BEST_PR, (user_id, exercise_id))
    current_best = cursor.fetchone()

    if not is_new_pr(weight, reps, current_best):
        return None

    # Append a new milestone row rather than updating so full PR progression history stays intact.
    cursor.execute(
        queries.INSERT_PERSONAL_RECORD,
        (user_id, exercise_id, weight, reps, date_achieved.isoformat()),
    )
    record_id = int(cursor.lastrowid)

    cursor.execute(queries.SELECT_EXERCISE_BY_ID, (exercise_id,))
    exercise = cursor.fetchone()
    exercise_name = exercise["Name"] if exercise else f"Exercise #{exercise_id}"

    return {
        "RecordID": record_id,
        "UserID": user_id,
        "ExerciseID": exercise_id,
        "ExerciseName": exercise_name,
        "Weight": weight,
        "Reps": reps,
        "DateAchieved": date_achieved,
    }
