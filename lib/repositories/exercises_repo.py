"""Direct-SQL repository for Exercises CRUD, search, filter, and sort."""

from __future__ import annotations

from lib import queries
from lib.db import get_cursor, transaction
from lib.exceptions import ValidationError

# Allow-listed ORDER BY expressions to prevent SQL injection in dynamic sorting.
_EXERCISE_SORT_MAP = {
    "name_asc": "Name ASC, Equipment ASC",
    "name_desc": "Name DESC, Equipment ASC",
    "muscle_asc": "MuscleGroup ASC, Name ASC",
    "equipment_asc": "Equipment ASC, Name ASC",
}


def list_filter_options() -> dict[str, list[str]]:
    """Fetch distinct MuscleGroup and Equipment choices for filter dropdowns."""
    with get_cursor(dictionary=False) as (_, cursor):
        cursor.execute(queries.SELECT_DISTINCT_MUSCLE_GROUPS)
        muscle_groups = [row[0] for row in cursor.fetchall()]
        cursor.execute(queries.SELECT_DISTINCT_EQUIPMENT)
        equipment = [row[0] for row in cursor.fetchall()]
    return {"muscle_groups": muscle_groups, "equipment": equipment}


def count_by_muscle_group() -> dict[str, int]:
    """Return {MuscleGroup: count} aggregated directly in SQL via GROUP BY."""
    with get_cursor(dictionary=False) as (_, cursor):
        cursor.execute(queries.SELECT_EXERCISE_COUNTS_BY_MUSCLE)
        return {row[0]: int(row[1]) for row in cursor.fetchall()}


def search_filter_sort(
    search: str = "",
    muscle_group: str = "",
    equipment: str = "",
    sort_by: str = "name_asc",
) -> list[dict]:
    """Query Exercises with optional substring search, category filters, and safe sort."""
    clauses: list[str] = []
    params: list[str] = []

    clean_search = (search or "").strip()
    clean_muscle = (muscle_group or "").strip()
    clean_equipment = (equipment or "").strip()

    if clean_search:
        clauses.append("Name LIKE %s")
        params.append(f"%{clean_search}%")
    if clean_muscle:
        clauses.append("MuscleGroup = %s")
        params.append(clean_muscle)
    if clean_equipment:
        clauses.append("Equipment = %s")
        params.append(clean_equipment)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    order_sql = _EXERCISE_SORT_MAP.get(sort_by, _EXERCISE_SORT_MAP["name_asc"])

    # Parameterized SELECT with optional filters and allow-listed ORDER BY clause.
    sql = f"""
        SELECT ExerciseID, Name, MuscleGroup, Equipment
        FROM Exercises
        {where_sql}
        ORDER BY {order_sql}
    """
    with get_cursor() as (_, cursor):
        cursor.execute(sql, tuple(params))
        return cursor.fetchall()


def get_by_id(exercise_id: int) -> dict | None:
    """Fetch a single exercise row by ExerciseID."""
    with get_cursor() as (_, cursor):
        cursor.execute(queries.SELECT_EXERCISE_BY_ID, (exercise_id,))
        return cursor.fetchone()


def _validate_exercise_fields(name: str, muscle_group: str, equipment: str) -> tuple[str, str, str]:
    clean_name = (name or "").strip()
    clean_muscle = (muscle_group or "").strip()
    clean_equipment = (equipment or "").strip()
    if not clean_name:
        raise ValidationError("Exercise name is required.")
    if len(clean_name) > 100:
        raise ValidationError("Exercise name must be 100 characters or fewer.")
    if not clean_muscle:
        raise ValidationError("Muscle group is required.")
    if len(clean_muscle) > 50:
        raise ValidationError("Muscle group must be 50 characters or fewer.")
    if not clean_equipment:
        raise ValidationError("Equipment is required.")
    if len(clean_equipment) > 50:
        raise ValidationError("Equipment must be 50 characters or fewer.")
    return clean_name, clean_muscle, clean_equipment


def create(name: str, muscle_group: str, equipment: str) -> int:
    """Insert a new exercise into Exercises and return its ExerciseID."""
    clean_name, clean_muscle, clean_equipment = _validate_exercise_fields(
        name, muscle_group, equipment
    )
    with transaction() as (_, cursor):
        cursor.execute(queries.INSERT_EXERCISE, (clean_name, clean_muscle, clean_equipment))
        return int(cursor.lastrowid)


def update(exercise_id: int, name: str, muscle_group: str, equipment: str) -> bool:
    """Update an existing exercise's Name, MuscleGroup, and Equipment."""
    clean_name, clean_muscle, clean_equipment = _validate_exercise_fields(
        name, muscle_group, equipment
    )
    with transaction() as (_, cursor):
        cursor.execute(
            queries.UPDATE_EXERCISE, (clean_name, clean_muscle, clean_equipment, exercise_id)
        )
        return cursor.rowcount > 0


def delete(exercise_id: int) -> bool:
    """Delete an exercise (rejected by FK RESTRICT if referenced by Sets or PRs)."""
    with transaction() as (_, cursor):
        cursor.execute(queries.DELETE_EXERCISE, (exercise_id,))
        return cursor.rowcount > 0
