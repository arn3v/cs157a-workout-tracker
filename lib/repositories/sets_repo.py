"""Direct-SQL repository for Sets CRUD operations."""

from __future__ import annotations

from lib import queries
from lib.db import get_cursor, transaction


def list_for_workout(workout_id: int, user_id: int) -> list[dict]:
    """List all sets belonging to a workout owned by user_id."""
    with get_cursor() as (_, cursor):
        cursor.execute(queries.SELECT_SETS_FOR_WORKOUT, (workout_id, user_id))
        return cursor.fetchall()


def get_by_id_for_user(set_id: int, user_id: int) -> dict | None:
    """Fetch a single set joined with workout ownership check."""
    with get_cursor() as (_, cursor):
        cursor.execute(queries.SELECT_SET_BY_ID_FOR_USER, (set_id, user_id))
        return cursor.fetchone()


def create(workout_id: int, exercise_id: int, set_number: int, weight, reps: int) -> int:
    """Insert a single set row and return the generated SetID."""
    with transaction() as (_, cursor):
        cursor.execute(
            queries.INSERT_SET,
            (workout_id, exercise_id, set_number, weight, reps),
        )
        return int(cursor.lastrowid)


def update_for_user(
    set_id: int, user_id: int, exercise_id: int, set_number: int, weight, reps: int
) -> bool:
    """Update a set row only if its parent workout belongs to user_id."""
    with transaction() as (_, cursor):
        cursor.execute(
            queries.UPDATE_SET_FOR_USER,
            (exercise_id, set_number, weight, reps, set_id, user_id),
        )
        return cursor.rowcount > 0


def delete_for_user(set_id: int, user_id: int) -> bool:
    """Delete a set row only if its parent workout belongs to user_id."""
    with transaction() as (_, cursor):
        cursor.execute(queries.DELETE_SET_FOR_USER, (set_id, user_id))
        return cursor.rowcount > 0
