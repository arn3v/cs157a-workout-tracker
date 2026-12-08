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


def prune_orphaned_prs(
    cursor,
    user_id: int,
    removed_sets: list[tuple[int, Decimal, int, date]],
) -> set[int]:
    """Delete PersonalRecords rows from deleted/edited sets if no remaining set backs them."""
    affected_exercises: set[int] = set()
    seen: set[tuple[int, Decimal, int, str]] = set()
    for ex_id, weight, reps, workout_date in removed_sets:
        date_str = workout_date.isoformat() if isinstance(workout_date, date) else str(workout_date)
        key = (int(ex_id), Decimal(str(weight)), int(reps), date_str)
        if key in seen:
            continue
        seen.add(key)
        affected_exercises.add(key[0])

        cursor.execute(
            queries.COUNT_MATCHING_SETS_FOR_PR,
            (user_id, key[0], key[1], key[2], key[3]),
        )
        row = cursor.fetchone()
        if row and int(row["MatchCount"]) == 0:
            cursor.execute(
                queries.DELETE_MATCHING_PERSONAL_RECORDS,
                (user_id, key[0], key[1], key[2], key[3]),
            )
    return affected_exercises


def reconcile_best_prs_from_sets(cursor, user_id: int, exercise_ids: set[int]) -> None:
    """Promote the highest remaining logged set to PersonalRecords if it beats the current best."""
    for ex_id in exercise_ids:
        cursor.execute(queries.SELECT_BEST_SET_FOR_USER_EXERCISE, (user_id, ex_id))
        best_set = cursor.fetchone()
        if best_set:
            evaluate_and_record_pr(
                cursor,
                user_id,
                ex_id,
                Decimal(str(best_set["Weight"])),
                int(best_set["Reps"]),
                best_set["WorkoutDate"],
            )


def sync_pr_dates_for_workout(
    cursor,
    user_id: int,
    sets_snapshot: list[tuple[int, Decimal, int, date]],
    new_date: date,
) -> None:
    """Keep PersonalRecords.DateAchieved aligned when a workout's date is edited."""
    new_date_str = new_date.isoformat()
    seen: set[tuple[int, Decimal, int, str]] = set()
    for ex_id, weight, reps, old_date in sets_snapshot:
        old_date_str = old_date.isoformat() if isinstance(old_date, date) else str(old_date)
        if old_date_str == new_date_str:
            continue
        key = (int(ex_id), Decimal(str(weight)), int(reps), old_date_str)
        if key in seen:
            continue
        seen.add(key)
        cursor.execute(
            queries.COUNT_MATCHING_SETS_FOR_PR,
            (user_id, key[0], key[1], key[2], old_date_str),
        )
        row = cursor.fetchone()
        if row and int(row["MatchCount"]) == 0:
            cursor.execute(
                queries.UPDATE_MATCHING_PERSONAL_RECORD_DATE,
                (new_date_str, user_id, key[0], key[1], key[2], old_date_str),
            )
