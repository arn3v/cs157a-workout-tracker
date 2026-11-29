"""Tests verifying seed-data rules (>=15 rows, zero NULLs), SQL CRUD, and SQLi safety."""

from __future__ import annotations

from lib import auth
from lib.db import get_cursor
from lib.repositories import (
    exercises_repo,
    personal_records_repo,
    reports_repo,
)

ALL_TABLES = [
    "Users",
    "Exercises",
    "Programs",
    "Workouts",
    "Sets",
    "PersonalRecords",
]


def test_schema_has_no_nullable_columns():
    """Every column in all six BCNF tables must be NOT NULL."""
    with get_cursor() as (_, cursor):
        cursor.execute(
            """
            SELECT TABLE_NAME, COLUMN_NAME
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE()
              AND IS_NULLABLE = 'YES'
            """
        )
        nullable = cursor.fetchall()
    assert nullable == []


def test_seed_row_counts_at_least_fifteen_per_table():
    """Every table must contain at least 15 populated rows."""
    counts = {}
    with get_cursor(dictionary=False) as (_, cursor):
        for table in ALL_TABLES:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            counts[table] = int(cursor.fetchone()[0])
    for table, count in counts.items():
        assert count >= 15, f"{table} has {count} rows (< 15)"


def test_seed_data_contains_zero_nulls_across_all_columns():
    """Verify zero NULL values exist in any column of any seeded table."""
    with get_cursor(dictionary=False) as (_, cursor):
        cursor.execute(
            """
            SELECT TABLE_NAME, COLUMN_NAME
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE()
            """
        )
        columns = cursor.fetchall()

        for table_name, column_name in columns:
            cursor.execute(
                f"SELECT COUNT(*) FROM {table_name} WHERE {column_name} IS NULL"
            )
            null_count = int(cursor.fetchone()[0])
            assert null_count == 0, f"{table_name}.{column_name} contains NULLs"


def test_personal_records_direct_crud():
    """Explicitly exercise SELECT, INSERT, UPDATE, and DELETE on PersonalRecords."""
    rec_id = personal_records_repo.create(
        user_id=2,
        exercise_id=4,
        weight="95.00",
        reps=5,
        date_achieved="2026-11-27",
    )
    try:
        history = personal_records_repo.list_history_for_exercise(2, 4)
        assert any(r["RecordID"] == rec_id for r in history)

        assert (
            personal_records_repo.update_for_user(
                rec_id, 2, "100.00", 5, "2026-11-28"
            )
            is True
        )
        updated_hist = personal_records_repo.list_history_for_exercise(2, 4)
        updated = [r for r in updated_hist if r["RecordID"] == rec_id][0]
        assert str(updated["Weight"]) == "100.00"
    finally:
        assert personal_records_repo.delete_for_user(rec_id, 2) is True


def test_sql_injection_payloads_are_neutralized():
    """Verify parameterized SQL treats injection strings as harmless literal text."""
    assert auth.authenticate_user("' OR '1'='1", "anything") is None
    assert auth.authenticate_user("alex.rivera@example.com' -- ", "demo1234") is None

    ex_results = exercises_repo.search_filter_sort(
        search="Squat'; DROP TABLE Sets; --",
        sort_by="invalid_col; DROP TABLE Users;",
    )
    assert ex_results == []

    set_results = reports_repo.custom_search_sets(
        user_id=1,
        exercise_query="'; DELETE FROM Workouts; --",
    )
    assert set_results == []

    # Confirm tables remain intact after SQLi attempts.
    with get_cursor(dictionary=False) as (_, cursor):
        cursor.execute("SELECT COUNT(*) FROM Sets")
        assert int(cursor.fetchone()[0]) >= 15
