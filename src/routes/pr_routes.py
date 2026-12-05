"""Personal-record viewing and manual milestone management routes."""

from __future__ import annotations

from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for

from lib.exceptions import DatabaseConstraintError, ValidationError
from lib.repositories import exercises_repo, personal_records_repo
from lib.services import workout_service
from src.routes.helpers import current_user_id, login_required, resolve_pr_exercise_id

pr_bp = Blueprint("pr", __name__)


@pr_bp.route("/personal-records", methods=["GET", "POST"])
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
            return redirect(url_for("pr.personal_records", exercise_id=ex_id))
        except (ValidationError, DatabaseConstraintError) as err:
            flash(str(err), "danger")

    current_prs = personal_records_repo.list_current_best_for_user(user_id)
    selected_exercise_id = resolve_pr_exercise_id(
        user_id, request.args.get("exercise_id"), exercises, current_prs
    )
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


@pr_bp.route("/personal-records/<int:record_id>/delete", methods=["POST"])
@login_required
def delete_personal_record(record_id: int):
    """Delete a personal record row owned by the current user."""
    user_id = current_user_id()
    if personal_records_repo.delete_for_user(record_id, user_id):
        flash("Personal record entry deleted.", "success")
    else:
        flash("Personal record entry not found.", "warning")
    return redirect(url_for("pr.personal_records"))
