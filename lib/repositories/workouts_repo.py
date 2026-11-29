"""Direct-SQL repository for Workouts CRUD, filtering, and sorting.

Every query enforces user isolation in SQL via WHERE w.UserID = %s.
"""

from __future__ import annotations

from lib import queries
from lib.db import get_cursor, transaction
from lib.exceptions import ValidationError

_WORKOUT_SORT_MAP = {
    "date_desc": "w.Date DESC, w.WorkoutID DESC",
    "date_asc": "w.Date ASC, w.WorkoutID ASC",
    "volume_desc": "SessionVolume DESC, w.Date DESC",
    "sets_desc": "SetCount DESC, w.Date DESC",
}


def list_for_user(
    user_id: int,
    program_id: int | None = None,
    date_from: str = "",
    date_to: str = "",
    search: str = "",
    sort_by: str = "date_desc",
    limit: int | None = None,
) -> list[dict]:
    """List workouts owned by user_id with optional filters, aggregated volume, and sort."""
    clauses = ["w.UserID = %s"]
    params: list = [user_id]

    if program_id:
        clauses.append("w.ProgramID = %s")
        params.append(int(program_id))
    if date_from:
        clauses.append("w.Date >= %s")
        params.append(date_from)
    if date_to:
        clauses.append("w.Date <= %s")
        params.append(date_to)
    clean_search = (search or "").strip()
    if clean_search:
        clauses.append("(w.Notes LIKE %s OR p.Name LIKE %s)")
        like_term = f"%{clean_search}%"
        params.extend([like_term, like_term])

    order_sql = _WORKOUT_SORT_MAP.get(sort_by, _WORKOUT_SORT_MAP["date_desc"])
    limit_sql = f"LIMIT {int(limit)}" if limit is not None else ""

    # Parameterized SELECT aggregating set count and total tonnage per workout.
    sql = f"""
        SELECT
          w.WorkoutID,
          w.UserID,
          w.ProgramID,
          p.Name AS ProgramName,
          w.Date,
          w.Notes,
          COUNT(s.SetID) AS SetCount,
          COALESCE(SUM(s.Weight * s.Reps), 0.00) AS SessionVolume
        FROM Workouts w
        JOIN Programs p ON w.ProgramID = p.ProgramID
        LEFT JOIN Sets s ON w.WorkoutID = s.WorkoutID
        WHERE {' AND '.join(clauses)}
        GROUP BY w.WorkoutID, w.UserID, w.ProgramID, p.Name, w.Date, w.Notes
        ORDER BY {order_sql}
        {limit_sql}
    """
    with get_cursor() as (_, cursor):
        cursor.execute(sql, tuple(params))
        return cursor.fetchall()


def get_by_id_for_user(workout_id: int, user_id: int) -> dict | None:
    """Fetch a workout header only if owned by user_id."""
    with get_cursor() as (_, cursor):
        cursor.execute(queries.SELECT_WORKOUT_BY_ID_FOR_USER, (workout_id, user_id))
        return cursor.fetchone()


def create(user_id: int, program_id: int, workout_date: str, notes: str) -> int:
    """Insert a workout row and return its WorkoutID."""
    clean_notes = (notes or "").strip()
    if not clean_notes:
        raise ValidationError("Workout notes are required.")
    with transaction() as (_, cursor):
        cursor.execute(queries.INSERT_WORKOUT, (user_id, program_id, workout_date, clean_notes))
        return int(cursor.lastrowid)


def update_for_user(
    workout_id: int, user_id: int, program_id: int, workout_date: str, notes: str
) -> bool:
    """Update a workout's program, date, and notes if owned by user_id."""
    clean_notes = (notes or "").strip()
    if not clean_notes:
        raise ValidationError("Workout notes are required.")
    with transaction() as (_, cursor):
        cursor.execute(
            queries.UPDATE_WORKOUT_FOR_USER,
            (program_id, workout_date, clean_notes, workout_id, user_id),
        )
        return cursor.rowcount > 0


def delete_for_user(workout_id: int, user_id: int) -> bool:
    """Delete a workout owned by user_id (ON DELETE CASCADE removes its child Sets)."""
    with transaction() as (_, cursor):
        cursor.execute(queries.DELETE_WORKOUT_FOR_USER, (workout_id, user_id))
        return cursor.rowcount > 0
