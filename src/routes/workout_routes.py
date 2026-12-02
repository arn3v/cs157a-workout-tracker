"""Workout logging, history, set editing, and personal-record routes."""

from __future__ import annotations

from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for

from lib.exceptions import DatabaseConstraintError, NotFoundError, ValidationError
from lib.repositories import (
    exercises_repo,
    personal_records_repo,
    programs_repo,
    sets_repo,
    workouts_repo,
)
from lib.services import workout_service
from src.routes.helpers import current_user_id, login_required, parse_optional_int

workout_bp = Blueprint("workouts", __name__)


def _flash_pr_banners(prs: list[dict]) -> None:
    """Display prominent notifications whenever a logged or edited set achieves a PR."""
    for pr in prs:
        flash(
            f"New PR achieved on {pr['ExerciseName']}: "
            f"{pr['Weight']} lb x {pr['Reps']} reps ({pr['DateAchieved']})!",
            "info",
        )


@workout_bp.route("/workouts")
@login_required
def list_workouts():
    """List workouts owned by the current user with filter and sort controls."""
    user_id = current_user_id()
    program_id = parse_optional_int(request.args.get("program_id"))
    date_from = (request.args.get("date_from") or "").strip()
    date_to = (request.args.get("date_to") or "").strip()
    search = (request.args.get("search") or "").strip()
    sort_by = (request.args.get("sort_by") or "date_desc").strip()

    workouts = workouts_repo.list_for_user(
        user_id=user_id,
        program_id=program_id,
        date_from=date_from,
        date_to=date_to,
        search=search,
        sort_by=sort_by,
    )
    programs = programs_repo.list_all_with_usage(user_id)
    return render_template(
        "workouts/index.html",
        workouts=workouts,
        programs=programs,
        filters={
            "program_id": program_id,
            "date_from": date_from,
            "date_to": date_to,
            "search": search,
            "sort_by": sort_by,
        },
    )


@workout_bp.route("/workouts/new", methods=["GET", "POST"])
@login_required
def new_workout():
    """Log a new workout session and multiple exercise sets in one transaction."""
    user_id = current_user_id()
    programs = programs_repo.list_all_with_usage(user_id)
    exercises = exercises_repo.search_filter_sort(sort_by="name_asc")

    form_data = {
        "date": date.today().isoformat(),
        "program_id": programs[0]["ProgramID"] if programs else "",
        "notes": "",
        "rows": [{"exercise_id": "", "weight": "", "reps": ""}],
    }

    if request.method == "POST":
        workout_date = request.form.get("date", "")
        program_id = request.form.get("program_id", "")
        notes = request.form.get("notes", "")
        ex_ids = request.form.getlist("exercise_id[]")
        weights = request.form.getlist("weight[]")
        reps_list = request.form.getlist("reps[]")

        rows = []
        for ex_id, weight, reps in zip(ex_ids, weights, reps_list):
            if ex_id.strip() or weight.strip() or reps.strip():
                rows.append({"exercise_id": ex_id, "weight": weight, "reps": reps})

        form_data = {
            "date": workout_date,
            "program_id": parse_optional_int(program_id) or "",
            "notes": notes,
            "rows": rows or [{"exercise_id": "", "weight": "", "reps": ""}],
        }

        try:
            result = workout_service.log_workout_with_sets(
                user_id=user_id,
                program_id=program_id,
                workout_date=workout_date,
                notes=notes,
                sets_payload=rows,
            )
            flash(f"Logged workout with {result['SetCount']} set(s).", "success")
            _flash_pr_banners(result["AchievedPRs"])
            return redirect(url_for("workouts.detail", workout_id=result["WorkoutID"]))
        except (ValidationError, DatabaseConstraintError) as err:
            flash(str(err), "danger")

    return render_template(
        "workouts/new.html",
        programs=programs,
        exercises=exercises,
        form_data=form_data,
    )


@workout_bp.route("/workouts/<int:workout_id>")
@login_required
def detail(workout_id: int):
    """Display one workout owned by the current user with its sets and edit controls."""
    user_id = current_user_id()
    try:
        data = workout_service.get_workout_detail_for_user(workout_id, user_id)
    except NotFoundError:
        flash("Workout not found.", "warning")
        return redirect(url_for("workouts.list_workouts"))

    programs = programs_repo.list_all_with_usage(user_id)
    exercises = exercises_repo.search_filter_sort(sort_by="name_asc")
    total_volume = sum((s["SetVolume"] for s in data["sets"]), 0)

    # Flag sets in this session that are still the user's current best for that exercise.
    current_best = {
        (pr["ExerciseID"], pr["Weight"], pr["Reps"], pr["DateAchieved"])
        for pr in personal_records_repo.list_current_best_for_user(user_id)
    }
    workout_date = data["workout"]["Date"]
    pr_set_ids = {
        s["SetID"]
        for s in data["sets"]
        if (s["ExerciseID"], s["Weight"], s["Reps"], workout_date) in current_best
    }
    return render_template(
        "workouts/detail.html",
        workout=data["workout"],
        sets=data["sets"],
        programs=programs,
        exercises=exercises,
        total_volume=total_volume,
        pr_set_ids=pr_set_ids,
    )


@workout_bp.route("/workouts/<int:workout_id>/edit", methods=["POST"])
@login_required
def edit_workout(workout_id: int):
    """Update a workout's program, date, and notes."""
    user_id = current_user_id()
    program_id = request.form.get("program_id", "")
    workout_date = request.form.get("date", "")
    notes = request.form.get("notes", "")
    try:
        workout_service.update_workout_for_user(
            user_id, workout_id, program_id, workout_date, notes
        )
        flash("Workout details updated.", "success")
    except NotFoundError:
        flash("Workout not found.", "warning")
        return redirect(url_for("workouts.list_workouts"))
    except (ValidationError, DatabaseConstraintError) as err:
        flash(str(err), "danger")
    return redirect(url_for("workouts.detail", workout_id=workout_id))


@workout_bp.route("/workouts/<int:workout_id>/delete", methods=["POST"])
@login_required
def delete_workout(workout_id: int):
    """Delete a workout owned by the user (cascades child sets)."""
    user_id = current_user_id()
    try:
        workout_service.delete_workout_for_user(user_id, workout_id)
        flash(f"Workout #{workout_id} and its sets were deleted.", "success")
    except NotFoundError:
        flash("Workout not found.", "warning")
    return redirect(url_for("workouts.list_workouts"))


@workout_bp.route("/workouts/<int:workout_id>/sets/add", methods=["POST"])
@login_required
def add_set(workout_id: int):
    """Append a single set to an existing workout."""
    user_id = current_user_id()
    exercise_id = request.form.get("exercise_id", "")
    weight = request.form.get("weight", "")
    reps = request.form.get("reps", "")
    try:
        res = workout_service.add_set_to_workout(
            user_id, workout_id, exercise_id, weight, reps
        )
        flash(f"Added set #{res['SetNumber']} to workout.", "success")
        if res["NewPR"]:
            _flash_pr_banners([res["NewPR"]])
    except NotFoundError:
        flash("Workout not found.", "warning")
        return redirect(url_for("workouts.list_workouts"))
    except (ValidationError, DatabaseConstraintError) as err:
        flash(str(err), "danger")
    return redirect(url_for("workouts.detail", workout_id=workout_id))


@workout_bp.route("/sets/<int:set_id>/edit", methods=["GET", "POST"])
@login_required
def edit_set(set_id: int):
    """Edit an individual logged set owned by the current user."""
    user_id = current_user_id()
    existing = sets_repo.get_by_id_for_user(set_id, user_id)
    if not existing:
        flash("Set not found.", "warning")
        return redirect(url_for("workouts.list_workouts"))

    exercises = exercises_repo.search_filter_sort(sort_by="name_asc")

    if request.method == "POST":
        exercise_id = request.form.get("exercise_id", "")
        set_number = request.form.get("set_number", "")
        weight = request.form.get("weight", "")
        reps = request.form.get("reps", "")
        try:
            res = workout_service.update_set_for_user(
                user_id, set_id, exercise_id, set_number, weight, reps
            )
            flash("Set updated.", "success")
            if res["NewPR"]:
                _flash_pr_banners([res["NewPR"]])
            return redirect(url_for("workouts.detail", workout_id=res["WorkoutID"]))
        except NotFoundError:
            flash("Set not found.", "warning")
            return redirect(url_for("workouts.list_workouts"))
        except (ValidationError, DatabaseConstraintError) as err:
            flash(str(err), "danger")

    workout = workouts_repo.get_by_id_for_user(existing["WorkoutID"], user_id)
    return render_template(
        "workouts/edit_set.html", set_row=existing, exercises=exercises, workout=workout
    )


@workout_bp.route("/sets/<int:set_id>/delete", methods=["POST"])
@login_required
def delete_set(set_id: int):
    """Delete an individual set owned by the current user."""
    user_id = current_user_id()
    try:
        workout_id = workout_service.delete_set_for_user(user_id, set_id)
        flash("Set deleted.", "success")
        return redirect(url_for("workouts.detail", workout_id=workout_id))
    except NotFoundError:
        flash("Set not found.", "warning")
        return redirect(url_for("workouts.list_workouts"))


@workout_bp.route("/personal-records", methods=["GET", "POST"])
@login_required
def personal_records():
    """View personal-record history and manage PR entries directly."""
    user_id = current_user_id()
    exercises = exercises_repo.search_filter_sort(sort_by="name_asc")

    if request.method == "POST":
        try:
            ex_id, weight, reps = workout_service.parse_set_values(
                request.form.get("exercise_id"),
                request.form.get("weight"),
                request.form.get("reps"),
            )
            achieved_date = workout_service.parse_workout_date(
                request.form.get("date_achieved", "")
            )
            personal_records_repo.create(
                user_id, ex_id, weight, reps, achieved_date.isoformat()
            )
            flash("Personal record entry added.", "success")
            return redirect(url_for("workouts.personal_records", exercise_id=ex_id))
        except (ValidationError, DatabaseConstraintError) as err:
            flash(str(err), "danger")

    current_prs = personal_records_repo.list_current_best_for_user(user_id)

    # Default to an exercise the user actually holds a PR on, when there is one.
    selected_exercise_id = parse_optional_int(request.args.get("exercise_id"))
    if selected_exercise_id is None:
        if current_prs:
            selected_exercise_id = current_prs[0]["ExerciseID"]
        elif exercises:
            selected_exercise_id = exercises[0]["ExerciseID"]

    pr_history = (
        personal_records_repo.list_history_for_exercise(user_id, selected_exercise_id)
        if selected_exercise_id
        else []
    )
    return render_template(
        "workouts/personal_records.html",
        exercises=exercises,
        selected_exercise_id=selected_exercise_id,
        current_prs=current_prs,
        pr_history=pr_history,
        today=date.today().isoformat(),
    )


@workout_bp.route("/personal-records/<int:record_id>/delete", methods=["POST"])
@login_required
def delete_personal_record(record_id: int):
    """Delete a personal record row owned by the current user."""
    user_id = current_user_id()
    if personal_records_repo.delete_for_user(record_id, user_id):
        flash("Personal record entry deleted.", "success")
    else:
        flash("Personal record entry not found.", "warning")
    return redirect(url_for("workouts.personal_records"))
