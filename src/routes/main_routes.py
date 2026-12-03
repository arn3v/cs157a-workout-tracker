"""Primary navigation routes: root redirect, dashboard, and user profile."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from lib.exceptions import DatabaseConstraintError, ValidationError
from lib.repositories import (
    personal_records_repo,
    reports_repo,
    users_repo,
    workouts_repo,
)
from src.presenters.dashboard import build_dashboard_context
from src.routes.helpers import current_user_id, login_required

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    """Direct visitors straight to dashboard or login without a marketing page."""
    if "user_id" in session:
        return redirect(url_for("main.dashboard"))
    return redirect(url_for("auth.login"))


@main_bp.route("/dashboard")
@login_required
def dashboard():
    """Show recent workouts, current PRs, and summary training activity."""
    user_id = current_user_id()
    context = build_dashboard_context(
        trend_workouts=workouts_repo.list_for_user(user_id=user_id, limit=12),
        current_prs=personal_records_repo.list_current_best_for_user(user_id),
        monthly_counts=reports_repo.monthly_workout_counts(user_id),
        muscle_rows=reports_repo.volume_by_muscle_all_time(user_id),
        pr_history=reports_repo.pr_history_for_user(user_id),
        neglected=reports_repo.neglected_exercises(user_id),
    )
    return render_template("dashboard.html", **context)


@main_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    """View and update the signed-in user's Name and Email."""
    user_id = current_user_id()
    user = users_repo.get_by_id(user_id)
    if not user:
        session.clear()
        flash("Account not found. Please log in again.", "warning")
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        name = request.form.get("name", "")
        email = request.form.get("email", "")
        try:
            users_repo.update_profile(user_id, name, email)
            updated = users_repo.get_by_id(user_id)
            if updated:
                session["user_name"] = updated["Name"]
                session["user_email"] = updated["Email"]
                user = updated
            flash("Profile updated.", "success")
        except (ValidationError, DatabaseConstraintError) as err:
            flash(str(err), "danger")

    return render_template("profile.html", user=user)
