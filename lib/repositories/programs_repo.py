"""Direct-SQL repository for Programs CRUD operations."""

from __future__ import annotations

from lib import queries
from lib.db import get_cursor, transaction
from lib.exceptions import ValidationError


def list_all_with_usage(user_id: int) -> list[dict]:
    """List all programs ordered alphabetically with workout counts for the given user."""
    with get_cursor() as (_, cursor):
        cursor.execute(queries.SELECT_ALL_PROGRAMS, (user_id,))
        return cursor.fetchall()


def get_by_id(program_id: int) -> dict | None:
    """Fetch a single program by ProgramID."""
    with get_cursor() as (_, cursor):
        cursor.execute(queries.SELECT_PROGRAM_BY_ID, (program_id,))
        return cursor.fetchone()


def get_by_name(name: str) -> dict | None:
    """Fetch a single program by exact Name."""
    with get_cursor() as (_, cursor):
        cursor.execute(queries.SELECT_PROGRAM_BY_NAME, ((name or "").strip(),))
        return cursor.fetchone()


def _validate_program(name: str, duration_weeks: int) -> tuple[str, int]:
    clean_name = (name or "").strip()
    if not clean_name:
        raise ValidationError("Program name is required.")
    if len(clean_name) > 100:
        raise ValidationError("Program name must be 100 characters or fewer.")
    try:
        weeks = int(duration_weeks)
    except (TypeError, ValueError) as exc:
        raise ValidationError("Duration weeks must be a positive integer.") from exc
    if weeks <= 0 or weeks > 2_147_483_647:
        raise ValidationError("Duration weeks must be between 1 and 2147483647.")
    return clean_name, weeks


def create(name: str, duration_weeks: int) -> int:
    """Insert a new training program and return its ProgramID."""
    clean_name, weeks = _validate_program(name, duration_weeks)
    with transaction() as (_, cursor):
        cursor.execute(queries.INSERT_PROGRAM, (clean_name, weeks))
        return int(cursor.lastrowid)


def update(program_id: int, name: str, duration_weeks: int) -> bool:
    """Update a training program's name and duration."""
    clean_name, weeks = _validate_program(name, duration_weeks)
    with transaction() as (_, cursor):
        cursor.execute(queries.UPDATE_PROGRAM, (clean_name, weeks, program_id))
        return cursor.rowcount > 0


def delete(program_id: int) -> bool:
    """Delete a training program (blocked by FK RESTRICT if workouts reference it)."""
    with transaction() as (_, cursor):
        cursor.execute(queries.DELETE_PROGRAM, (program_id,))
        return cursor.rowcount > 0
