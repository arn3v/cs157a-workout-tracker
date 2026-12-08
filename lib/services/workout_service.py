"""Transactional workout logging, set management, and ownership-verified CRUD."""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation

from lib import queries
from lib.db import transaction
from lib.exceptions import NotFoundError, ValidationError
from lib.repositories import sets_repo, workouts_repo
from lib.services.pr_service import (
    evaluate_and_record_pr,
    prune_orphaned_prs,
    reconcile_best_prs_from_sets,
    sync_pr_dates_for_workout,
)


def parse_workout_date(raw_date: str | date) -> date:
    """Parse and validate an ISO YYYY-MM-DD workout date."""
    if isinstance(raw_date, date):
        return raw_date
    clean = (raw_date or "").strip()
    if not clean:
        raise ValidationError("Workout date is required.")
    try:
        return date.fromisoformat(clean)
    except ValueError as exc:
        raise ValidationError("Workout date must be in YYYY-MM-DD format.") from exc


def parse_set_values(raw_exercise_id, raw_weight, raw_reps, raw_set_number=None) -> tuple:
    """Validate and coerce exercise_id, weight (>= 0), reps (> 0), and optional set_number."""
    try:
        exercise_id = int(raw_exercise_id)
    except (TypeError, ValueError) as exc:
        raise ValidationError("Each set must select a valid exercise.") from exc
    if exercise_id <= 0:
        raise ValidationError("Each set must select a valid exercise.")

    try:
        raw_dec = Decimal(str(raw_weight).strip())
    except (InvalidOperation, AttributeError) as exc:
        raise ValidationError("Set weight must be a valid number (use 0 for bodyweight).") from exc
    if not raw_dec.is_finite() or raw_dec < Decimal("0") or raw_dec > Decimal("9999.99"):
        raise ValidationError("Set weight must be between 0.00 and 9999.99.")
    weight = raw_dec.quantize(Decimal("0.01"))

    try:
        reps = int(raw_reps)
    except (TypeError, ValueError) as exc:
        raise ValidationError("Set reps must be a positive integer.") from exc
    if reps <= 0 or reps > 2_147_483_647:
        raise ValidationError("Set reps must be between 1 and 2147483647.")

    if raw_set_number is None:
        return exercise_id, weight, reps

    try:
        set_number = int(raw_set_number)
    except (TypeError, ValueError) as exc:
        raise ValidationError("Set number must be a positive integer.") from exc
    if set_number <= 0 or set_number > 2_147_483_647:
        raise ValidationError("Set number must be between 1 and 2147483647.")
    return exercise_id, weight, reps, set_number


def log_workout_with_sets(
    user_id: int,
    program_id: int,
    workout_date: str | date,
    notes: str,
    sets_payload: list[dict],
) -> dict:
    """Create a workout, insert all its sets, and detect PRs inside one transaction."""
    parsed_date = parse_workout_date(workout_date)
    clean_notes = (notes or "").strip()
    if not clean_notes:
        raise ValidationError("Workout notes are required.")
    if len(clean_notes) > 255:
        raise ValidationError("Workout notes must be 255 characters or fewer.")

    try:
        clean_program_id = int(program_id)
    except (TypeError, ValueError) as exc:
        raise ValidationError("Please choose a valid training program.") from exc

    if not sets_payload:
        raise ValidationError("Log at least one set for the workout.")

    validated_sets = []
    for item in sets_payload:
        ex_id, weight, reps = parse_set_values(
            item.get("exercise_id"), item.get("weight"), item.get("reps")
        )
        validated_sets.append((ex_id, weight, reps))

    achieved_prs: list[dict] = []
    set_counters: dict[int, int] = defaultdict(int)

    with transaction() as (_, cursor):
        # Verify target program exists before inserting workout.
        cursor.execute(queries.SELECT_PROGRAM_BY_ID, (clean_program_id,))
        if not cursor.fetchone():
            raise ValidationError("Selected training program does not exist.")

        # Insert workout header.
        cursor.execute(
            queries.INSERT_WORKOUT,
            (user_id, clean_program_id, parsed_date.isoformat(), clean_notes),
        )
        workout_id = int(cursor.lastrowid)

        # Insert each set with per-exercise sequential SetNumber and check for new PRs.
        for ex_id, weight, reps in validated_sets:
            set_counters[ex_id] += 1
            set_number = set_counters[ex_id]
            cursor.execute(
                queries.INSERT_SET,
                (workout_id, ex_id, set_number, weight, reps),
            )
            new_pr = evaluate_and_record_pr(
                cursor, user_id, ex_id, weight, reps, parsed_date
            )
            if new_pr:
                achieved_prs.append(new_pr)

    return {
        "WorkoutID": workout_id,
        "SetCount": len(validated_sets),
        "AchievedPRs": achieved_prs,
    }


def get_workout_detail_for_user(workout_id: int, user_id: int) -> dict:
    """Return workout metadata and sets for workout_id if owned by user_id."""
    workout = workouts_repo.get_by_id_for_user(workout_id, user_id)
    if not workout:
        raise NotFoundError("Workout not found.")
    sets = sets_repo.list_for_workout(workout_id, user_id)
    return {"workout": workout, "sets": sets}


def add_set_to_workout(
    user_id: int, workout_id: int, raw_exercise_id, raw_weight, raw_reps
) -> dict:
    """Append a new set to an existing workout owned by user_id and evaluate PR."""
    ex_id, weight, reps = parse_set_values(raw_exercise_id, raw_weight, raw_reps)

    with transaction() as (_, cursor):
        cursor.execute(queries.SELECT_WORKOUT_BY_ID_FOR_USER, (workout_id, user_id))
        workout = cursor.fetchone()
        if not workout:
            raise NotFoundError("Workout not found.")

        cursor.execute(queries.SELECT_NEXT_SET_NUMBER, (workout_id, ex_id))
        next_num = int(cursor.fetchone()["NextSetNumber"])

        cursor.execute(queries.INSERT_SET, (workout_id, ex_id, next_num, weight, reps))
        set_id = int(cursor.lastrowid)

        new_pr = evaluate_and_record_pr(
            cursor, user_id, ex_id, weight, reps, workout["Date"]
        )

    return {"SetID": set_id, "SetNumber": next_num, "NewPR": new_pr}


def update_set_for_user(
    user_id: int,
    set_id: int,
    raw_exercise_id,
    raw_set_number,
    raw_weight,
    raw_reps,
) -> dict:
    """Update a set owned by user_id and evaluate whether the updated set sets a PR."""
    ex_id, weight, reps, set_number = parse_set_values(
        raw_exercise_id, raw_weight, raw_reps, raw_set_number
    )

    with transaction() as (_, cursor):
        cursor.execute(queries.SELECT_SET_BY_ID_FOR_USER, (set_id, user_id))
        existing = cursor.fetchone()
        if not existing:
            raise NotFoundError("Set not found.")

        cursor.execute(
            queries.UPDATE_SET_FOR_USER,
            (ex_id, set_number, weight, reps, set_id, user_id),
        )

        old_tuple = (
            int(existing["ExerciseID"]),
            Decimal(str(existing["Weight"])),
            int(existing["Reps"]),
            existing["WorkoutDate"],
        )
        affected: set[int] = set()
        if (old_tuple[0], old_tuple[1], old_tuple[2]) != (ex_id, weight, reps):
            affected = prune_orphaned_prs(cursor, user_id, [old_tuple])

        new_pr = evaluate_and_record_pr(
            cursor, user_id, ex_id, weight, reps, existing["WorkoutDate"]
        )
        if affected:
            reconcile_best_prs_from_sets(cursor, user_id, affected | {ex_id})

    return {"WorkoutID": existing["WorkoutID"], "SetID": set_id, "NewPR": new_pr}


def delete_set_for_user(user_id: int, set_id: int) -> int:
    """Delete a set owned by user_id, clean up orphaned PRs, and return its WorkoutID."""
    with transaction() as (_, cursor):
        cursor.execute(queries.SELECT_SET_BY_ID_FOR_USER, (set_id, user_id))
        existing = cursor.fetchone()
        if not existing:
            raise NotFoundError("Set not found.")

        cursor.execute(queries.DELETE_SET_FOR_USER, (set_id, user_id))
        affected = prune_orphaned_prs(
            cursor,
            user_id,
            [
                (
                    int(existing["ExerciseID"]),
                    Decimal(str(existing["Weight"])),
                    int(existing["Reps"]),
                    existing["WorkoutDate"],
                )
            ],
        )
        reconcile_best_prs_from_sets(cursor, user_id, affected)

    return int(existing["WorkoutID"])


def update_workout_for_user(
    user_id: int, workout_id: int, program_id: int, raw_date: str, notes: str
) -> None:
    """Update workout metadata if owned by user_id and sync PR dates on date change."""
    parsed_date = parse_workout_date(raw_date)
    clean_notes = (notes or "").strip()
    if not clean_notes:
        raise ValidationError("Workout notes are required.")
    if len(clean_notes) > 255:
        raise ValidationError("Workout notes must be 255 characters or fewer.")
    try:
        clean_program_id = int(program_id)
    except (TypeError, ValueError) as exc:
        raise ValidationError("Please choose a valid training program.") from exc

    with transaction() as (_, cursor):
        cursor.execute(queries.SELECT_WORKOUT_BY_ID_FOR_USER, (workout_id, user_id))
        existing = cursor.fetchone()
        if not existing:
            raise NotFoundError("Workout not found.")

        cursor.execute(queries.SELECT_PROGRAM_BY_ID, (clean_program_id,))
        if not cursor.fetchone():
            raise ValidationError("Selected training program does not exist.")

        sets_snapshot: list[tuple[int, Decimal, int, date]] = []
        if existing["Date"] != parsed_date:
            cursor.execute(queries.SELECT_SETS_FOR_WORKOUT_PR_SYNC, (workout_id, user_id))
            sets_snapshot = [
                (int(r["ExerciseID"]), Decimal(str(r["Weight"])), int(r["Reps"]), r["WorkoutDate"])
                for r in cursor.fetchall()
            ]

        cursor.execute(
            queries.UPDATE_WORKOUT_FOR_USER,
            (clean_program_id, parsed_date.isoformat(), clean_notes, workout_id, user_id),
        )
        if sets_snapshot:
            sync_pr_dates_for_workout(cursor, user_id, sets_snapshot, parsed_date)


def delete_workout_for_user(user_id: int, workout_id: int) -> None:
    """Delete a workout owned by user_id, cascade child sets, and clean up orphaned PRs."""
    with transaction() as (_, cursor):
        cursor.execute(queries.SELECT_SETS_FOR_WORKOUT_PR_SYNC, (workout_id, user_id))
        removed_sets = [
            (int(r["ExerciseID"]), Decimal(str(r["Weight"])), int(r["Reps"]), r["WorkoutDate"])
            for r in cursor.fetchall()
        ]
        cursor.execute(queries.DELETE_WORKOUT_FOR_USER, (workout_id, user_id))
        if cursor.rowcount == 0:
            raise NotFoundError("Workout not found.")

        if removed_sets:
            affected = prune_orphaned_prs(cursor, user_id, removed_sets)
            reconcile_best_prs_from_sets(cursor, user_id, affected)
