"""Direct-SQL reporting and custom search repository."""

from __future__ import annotations

from lib import queries
from lib.db import get_cursor

_SET_SEARCH_SORT_MAP = {
    "weight_desc": "s.Weight DESC, w.Date DESC, s.SetID DESC",
    "date_desc": "w.Date DESC, s.Weight DESC, s.SetID DESC",
    "volume_desc": "SetVolume DESC, w.Date DESC",
    "reps_desc": "s.Reps DESC, s.Weight DESC",
}

CUSTOM_SEARCH_SQL_PREVIEW = """
SELECT s.SetID, w.WorkoutID, w.Date, p.Name AS ProgramName,
       e.Name AS ExerciseName, e.MuscleGroup, e.Equipment,
       s.SetNumber, s.Weight, s.Reps, (s.Weight * s.Reps) AS SetVolume
FROM Sets s
JOIN Workouts w ON s.WorkoutID = w.WorkoutID
JOIN Programs p ON w.ProgramID = p.ProgramID
JOIN Exercises e ON s.ExerciseID = e.ExerciseID
WHERE w.UserID = %s [AND optional date_from / date_to / Weight >= %s / MuscleGroup = %s / Name LIKE %s]
ORDER BY ...
"""


def weekly_volume_by_muscle(user_id: int, min_volume: float = 0.0) -> list[dict]:
    """Aggregate weekly training volume SUM(Weight * Reps) grouped by week and muscle group."""
    with get_cursor() as (_, cursor):
        cursor.execute(queries.REPORT_WEEKLY_VOLUME_BY_MUSCLE, (user_id, min_volume))
        return cursor.fetchall()


def monthly_workout_counts(user_id: int) -> list[dict]:
    """Aggregate workout counts per calendar month (YYYY-MM) for a user."""
    with get_cursor() as (_, cursor):
        cursor.execute(queries.REPORT_MONTHLY_WORKOUT_COUNTS, (user_id,))
        return cursor.fetchall()


def workouts_by_program(user_id: int, program_id: int) -> list[dict]:
    """Return workouts and volume totals for one user and one training program."""
    with get_cursor() as (_, cursor):
        cursor.execute(queries.REPORT_WORKOUTS_BY_PROGRAM, (user_id, program_id))
        return cursor.fetchall()


def neglected_exercises(user_id: int, days: int = 21) -> list[dict]:
    """Find exercises not trained by user_id within the last N days."""
    with get_cursor() as (_, cursor):
        cursor.execute(queries.REPORT_NEGLECTED_EXERCISES, (user_id, int(days)))
        return cursor.fetchall()


def custom_search_sets(
    user_id: int,
    date_from: str = "",
    date_to: str = "",
    min_weight: float | None = None,
    muscle_group: str = "",
    exercise_query: str = "",
    sort_by: str = "weight_desc",
) -> list[dict]:
    """Custom SQL search across logged sets with date range, weight floor, and muscle filter."""
    clauses = ["w.UserID = %s"]
    params: list = [user_id]

    if date_from:
        clauses.append("w.Date >= %s")
        params.append(date_from)
    if date_to:
        clauses.append("w.Date <= %s")
        params.append(date_to)
    if min_weight is not None:
        clauses.append("s.Weight >= %s")
        params.append(min_weight)
    clean_muscle = (muscle_group or "").strip()
    if clean_muscle:
        clauses.append("e.MuscleGroup = %s")
        params.append(clean_muscle)
    clean_query = (exercise_query or "").strip()
    if clean_query:
        clauses.append("e.Name LIKE %s")
        params.append(f"%{clean_query}%")

    order_sql = _SET_SEARCH_SORT_MAP.get(sort_by, _SET_SEARCH_SORT_MAP["weight_desc"])

    # Parameterized multi-table JOIN query for custom set-level search/filter/sort.
    sql = f"""
        SELECT
          s.SetID,
          w.WorkoutID,
          w.Date,
          p.Name AS ProgramName,
          e.ExerciseID,
          e.Name AS ExerciseName,
          e.MuscleGroup,
          e.Equipment,
          s.SetNumber,
          s.Weight,
          s.Reps,
          (s.Weight * s.Reps) AS SetVolume
        FROM Sets s
        JOIN Workouts w ON s.WorkoutID = w.WorkoutID
        JOIN Programs p ON w.ProgramID = p.ProgramID
        JOIN Exercises e ON s.ExerciseID = e.ExerciseID
        WHERE {' AND '.join(clauses)}
        ORDER BY {order_sql}
    """
    with get_cursor() as (_, cursor):
        cursor.execute(sql, tuple(params))
        return cursor.fetchall()


def volume_by_muscle_all_time(user_id: int) -> list[dict]:
    """Aggregate lifetime set count and volume SUM(Weight * Reps) per muscle group for a user."""
    with get_cursor() as (_, cursor):
        cursor.execute(queries.REPORT_VOLUME_BY_MUSCLE_ALL_TIME, (user_id,))
        return cursor.fetchall()


def pr_history_for_user(user_id: int) -> list[dict]:
    """Return every PR entry for a user, ordered by exercise then date (oldest first)."""
    with get_cursor() as (_, cursor):
        cursor.execute(queries.REPORT_PR_HISTORY_FOR_USER, (user_id,))
        return cursor.fetchall()
