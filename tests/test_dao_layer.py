"""Automated tests for the Phase 4 DAO, service, auth, and connection layers."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from lib import auth
from lib.db import check_connection
from lib.exceptions import (
    DatabaseConnectionError,
    DatabaseConstraintError,
    NotFoundError,
    ValidationError,
)
from lib.repositories import (
    exercises_repo,
    personal_records_repo,
    programs_repo,
    reports_repo,
    users_repo,
    workouts_repo,
)
from lib.services.pr_service import is_new_pr
from lib.services.workout_service import (
    add_set_to_workout,
    delete_set_for_user,
    delete_workout_for_user,
    get_workout_detail_for_user,
    log_workout_with_sets,
    update_set_for_user,
    update_workout_for_user,
)


def test_database_connectivity():
    """Verify check_connection succeeds against the running MySQL 8.0 instance."""
    assert check_connection() is True


def test_connection_error_handling(monkeypatch):
    """Verify unreachable MySQL raises DatabaseConnectionError cleanly."""
    monkeypatch.setenv("MYSQL_PORT", "39999")
    monkeypatch.setenv("MYSQL_CONNECT_TIMEOUT", "1")
    with pytest.raises(DatabaseConnectionError):
        check_connection()


def test_user_auth_and_crud_lifecycle():
    """Verify register, authenticate, update profile, duplicate email error, and delete."""
    email = "pytest.lifter@example.com"
    created = auth.register_user("Pytest Lifter", email, "secure123")
    user_id = created["UserID"]
    try:
        assert auth.authenticate_user(email, "secure123") == {
            "UserID": user_id,
            "Name": "Pytest Lifter",
            "Email": email,
        }
        assert auth.authenticate_user(email, "wrongpass") is None

        with pytest.raises(DatabaseConstraintError):
            auth.register_user("Duplicate", email, "secure123")

        assert users_repo.update_profile(user_id, "Updated Lifter", email) is True
        fetched = users_repo.get_by_id(user_id)
        assert fetched is not None
        assert fetched["Name"] == "Updated Lifter"
    finally:
        assert users_repo.delete(user_id) is True


def test_exercises_crud_search_filter_sort_and_restrict():
    """Verify exercise CRUD, filtered search, sort, and FK RESTRICT delete protection."""
    ex_id = exercises_repo.create("Tempo Front Squat", "Legs", "Barbell")
    try:
        matches = exercises_repo.search_filter_sort(
            search="Tempo Front", muscle_group="Legs", equipment="Barbell", sort_by="name_asc"
        )
        assert any(row["ExerciseID"] == ex_id for row in matches)

        counts = exercises_repo.count_by_muscle_group()
        assert counts["Legs"] >= 1
        assert sum(counts.values()) >= 25

        assert exercises_repo.update(ex_id, "Paused Front Squat", "Legs", "Barbell") is True
        updated = exercises_repo.get_by_id(ex_id)
        assert updated["Name"] == "Paused Front Squat"

        # ExerciseID 1 (Back Squat) is referenced in seeded Sets and PersonalRecords.
        with pytest.raises(DatabaseConstraintError):
            exercises_repo.delete(1)
    finally:
        assert exercises_repo.delete(ex_id) is True


def test_programs_crud_and_restrict():
    """Verify program CRUD and FK RESTRICT delete protection on referenced program."""
    prog_id = programs_repo.create("Pytest Block 4W", 4)
    try:
        assert programs_repo.update(prog_id, "Pytest Block 6W", 6) is True
        fetched = programs_repo.get_by_id(prog_id)
        assert fetched["DurationWeeks"] == 6

        with pytest.raises(DatabaseConstraintError):
            programs_repo.delete(1)
    finally:
        assert programs_repo.delete(prog_id) is True


def test_pr_comparison_rule():
    """Verify PR rule: heavier weight beats, or equal weight with strictly more reps beats."""
    current = {"Weight": Decimal("225.00"), "Reps": 5}
    assert is_new_pr(Decimal("225.00"), 5, None) is True
    assert is_new_pr(Decimal("230.00"), 1, current) is True
    assert is_new_pr(Decimal("225.00"), 6, current) is True
    assert is_new_pr(Decimal("225.00"), 5, current) is False
    assert is_new_pr(Decimal("220.00"), 10, current) is False


def test_transactional_workout_rollback_on_bad_set():
    """Verify a failing set rolls back the entire workout transaction."""
    before_count = len(workouts_repo.list_for_user(1))
    with pytest.raises(DatabaseConstraintError):
        log_workout_with_sets(
            user_id=1,
            program_id=1,
            workout_date="2026-11-28",
            notes="Should rollback cleanly",
            sets_payload=[
                {"exercise_id": 1, "weight": "135", "reps": "5"},
                {"exercise_id": 999999, "weight": "135", "reps": "5"},
            ],
        )
    after_count = len(workouts_repo.list_for_user(1))
    assert after_count == before_count


def test_workout_sets_pr_crud_and_cascade_delete():
    """Verify logging a workout detects PR, supports edits/deletes, and cascades cleanly."""
    # Create an isolated user and exercise so PR cleanup is straightforward.
    user = auth.register_user("PR Tester", "pr.tester@example.com", "pass1234")
    user_id = user["UserID"]
    workout_id = None
    try:
        result = log_workout_with_sets(
            user_id=user_id,
            program_id=1,
            workout_date="2026-11-28",
            notes="PR detection test session",
            sets_payload=[
                {"exercise_id": 1, "weight": "200.00", "reps": "5"},
                {"exercise_id": 1, "weight": "200.00", "reps": "6"},
            ],
        )
        workout_id = result["WorkoutID"]
        assert result["SetCount"] == 2
        assert len(result["AchievedPRs"]) == 2

        detail = get_workout_detail_for_user(workout_id, user_id)
        assert len(detail["sets"]) == 2
        first_set_id = detail["sets"][0]["SetID"]

        # Update workout header (including date) and verify PR DateAchieved syncs.
        update_workout_for_user(user_id, workout_id, 1, "2026-11-29", "Updated notes")
        synced_prs = personal_records_repo.list_history_for_exercise(user_id, 1)
        assert all(str(r["DateAchieved"]) == "2026-11-29" for r in synced_prs)

        added = add_set_to_workout(user_id, workout_id, 1, "215", "3")
        assert added["SetNumber"] == 3
        assert added["NewPR"] is not None

        # Edit first set weight and verify PR triggers for higher weight and drops old 200x5 PR.
        edit_res = update_set_for_user(user_id, first_set_id, 1, 1, "220", "2")
        assert edit_res["NewPR"] is not None
        mid_prs = personal_records_repo.list_history_for_exercise(user_id, 1)
        assert all(not (Decimal(str(r["Weight"])) == Decimal("200.00") and r["Reps"] == 5) for r in mid_prs)

        # Delete second set individually.
        second_set_id = detail["sets"][1]["SetID"]
        assert delete_set_for_user(user_id, second_set_id) == workout_id

        # Delete workout (cascades remaining sets and cleans up orphaned PRs) and verify gone.
        delete_workout_for_user(user_id, workout_id)
        workout_id = None
        with pytest.raises(NotFoundError):
            get_workout_detail_for_user(result["WorkoutID"], user_id)
        assert personal_records_repo.list_history_for_exercise(user_id, 1) == []
    finally:
        if workout_id is not None:
            workouts_repo.delete_for_user(workout_id, user_id)
        users_repo.delete(user_id)


def test_cross_user_isolation():
    """Verify User 2 (Maya) cannot view, edit, or delete User 1 (Alex) workouts or sets."""
    maya_workouts = workouts_repo.list_for_user(2)
    assert all(w["UserID"] == 2 for w in maya_workouts)

    with pytest.raises(NotFoundError):
        get_workout_detail_for_user(1, 2)

    with pytest.raises(NotFoundError):
        delete_workout_for_user(2, 1)

    with pytest.raises(NotFoundError):
        update_workout_for_user(2, 1, 1, "2026-11-28", "Tampered")

    # Verify Alex's WorkoutID 1 is untouched.
    alex_workout = get_workout_detail_for_user(1, 1)
    assert alex_workout["workout"]["WorkoutID"] == 1


def test_reports_and_custom_search():
    """Verify weekly volume, PR history, monthly counts, program filter, and custom search."""
    weekly = reports_repo.weekly_volume_by_muscle(1)
    assert len(weekly) >= 5

    pr_hist = personal_records_repo.list_history_for_exercise(1, 1)
    assert len(pr_hist) >= 5

    monthly = reports_repo.monthly_workout_counts(1)
    assert len(monthly) >= 3

    prog_workouts = reports_repo.workouts_by_program(1, 5)
    assert len(prog_workouts) >= 5

    heavy_sets = reports_repo.custom_search_sets(
        user_id=1,
        date_from="2026-10-01",
        date_to="2026-11-30",
        min_weight=200.0,
        sort_by="weight_desc",
    )
    assert len(heavy_sets) >= 10
    assert all(Decimal(row["Weight"]) >= Decimal("200.00") for row in heavy_sets)

    neglected = reports_repo.neglected_exercises(1, days=21)
    assert len(neglected) >= 1


def test_validation_rejects_invalid_inputs():
    """Verify domain validation catches bad dates, empty notes, and non-positive reps."""
    with pytest.raises(ValidationError):
        log_workout_with_sets(
            user_id=1,
            program_id=1,
            workout_date="invalid-date",
            notes="Valid notes",
            sets_payload=[{"exercise_id": 1, "weight": "100", "reps": "5"}],
        )
    with pytest.raises(ValidationError):
        log_workout_with_sets(
            user_id=1,
            program_id=1,
            workout_date=date(2026, 11, 28),
            notes="   ",
            sets_payload=[{"exercise_id": 1, "weight": "100", "reps": "5"}],
        )
    with pytest.raises(ValidationError):
        log_workout_with_sets(
            user_id=1,
            program_id=1,
            workout_date="2026-11-28",
            notes="Valid notes",
            sets_payload=[{"exercise_id": 1, "weight": "100", "reps": "0"}],
        )
    for bad_weight, bad_reps in [("NaN", "5"), ("-0.001", "5"), ("100", "2147483648")]:
        with pytest.raises(ValidationError):
            log_workout_with_sets(
                user_id=1,
                program_id=1,
                workout_date="2026-11-28",
                notes="Valid notes",
                sets_payload=[{"exercise_id": 1, "weight": bad_weight, "reps": bad_reps}],
            )
    with pytest.raises(ValidationError):
        update_workout_for_user(1, 1, "not-an-id", "2026-11-28", "Valid notes")
    with pytest.raises(ValidationError):
        programs_repo.create("Overflow Program", 2_147_483_648)
