"""Direct-SQL repository for PersonalRecords CRUD and PR history queries."""

from __future__ import annotations

from lib import queries
from lib.db import get_cursor, transaction


def get_current_best(user_id: int, exercise_id: int) -> dict | None:
    """Return the highest PersonalRecord for (user_id, exercise_id) under Weight/Reps order."""
    with get_cursor() as (_, cursor):
        cursor.execute(queries.SELECT_CURRENT_BEST_PR, (user_id, exercise_id))
        return cursor.fetchone()


def list_history_for_exercise(user_id: int, exercise_id: int) -> list[dict]:
    """Return chronological PR progression for one user and one exercise."""
    with get_cursor() as (_, cursor):
        cursor.execute(queries.SELECT_PR_HISTORY_FOR_USER_EXERCISE, (user_id, exercise_id))
        return cursor.fetchall()


def list_current_best_for_user(user_id: int) -> list[dict]:
    """Return each exercise's latest/highest PR for user_id."""
    with get_cursor() as (_, cursor):
        cursor.execute(queries.SELECT_ALL_CURRENT_PRS_FOR_USER, (user_id,))
        return cursor.fetchall()


def create(user_id: int, exercise_id: int, weight, reps: int, date_achieved: str) -> int:
    """Insert a new PersonalRecords milestone and return its RecordID."""
    with transaction() as (_, cursor):
        cursor.execute(
            queries.INSERT_PERSONAL_RECORD,
            (user_id, exercise_id, weight, reps, date_achieved),
        )
        return int(cursor.lastrowid)


def update_for_user(
    record_id: int, user_id: int, weight, reps: int, date_achieved: str
) -> bool:
    """Update a PersonalRecords row owned by user_id."""
    with transaction() as (_, cursor):
        cursor.execute(
            queries.UPDATE_PERSONAL_RECORD_FOR_USER,
            (weight, reps, date_achieved, record_id, user_id),
        )
        return cursor.rowcount > 0


def delete_for_user(record_id: int, user_id: int) -> bool:
    """Delete a PersonalRecords row owned by user_id."""
    with transaction() as (_, cursor):
        cursor.execute(queries.DELETE_PERSONAL_RECORD_FOR_USER, (record_id, user_id))
        return cursor.rowcount > 0
