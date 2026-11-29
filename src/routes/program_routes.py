"""Training program CRUD routes."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for

from lib.exceptions import DatabaseConstraintError, ValidationError
from lib.repositories import programs_repo
from src.routes.helpers import current_user_id, login_required

program_bp = Blueprint("programs", __name__, url_prefix="/programs")


@program_bp.route("", methods=["GET", "POST"])
@login_required
def index():
    """List training programs and handle creating a new program."""
    user_id = current_user_id()
    if request.method == "POST":
        name = request.form.get("name", "")
        duration_weeks = request.form.get("duration_weeks", "")
        try:
            programs_repo.create(name, duration_weeks)
            flash(f"Created program '{name.strip()}'.", "success")
            return redirect(url_for("programs.index"))
        except (ValidationError, DatabaseConstraintError) as err:
            flash(str(err), "danger")

    programs = programs_repo.list_all_with_usage(user_id)
    return render_template("programs/index.html", programs=programs)


@program_bp.route("/<int:program_id>/edit", methods=["GET", "POST"])
@login_required
def edit(program_id: int):
    """Edit an existing training program."""
    program = programs_repo.get_by_id(program_id)
    if not program:
        flash("Program not found.", "warning")
        return redirect(url_for("programs.index"))

    if request.method == "POST":
        name = request.form.get("name", "")
        duration_weeks = request.form.get("duration_weeks", "")
        try:
            programs_repo.update(program_id, name, duration_weeks)
            flash("Program updated.", "success")
            return redirect(url_for("programs.index"))
        except (ValidationError, DatabaseConstraintError) as err:
            flash(str(err), "danger")
            program = {
                "ProgramID": program_id,
                "Name": name,
                "DurationWeeks": duration_weeks,
            }

    return render_template("programs/edit.html", program=program)


@program_bp.route("/<int:program_id>/delete", methods=["POST"])
@login_required
def delete(program_id: int):
    """Delete a training program if no workouts reference it."""
    try:
        if programs_repo.delete(program_id):
            flash("Program deleted.", "success")
        else:
            flash("Program not found.", "warning")
    except DatabaseConstraintError as err:
        flash(str(err), "danger")
    return redirect(url_for("programs.index"))
