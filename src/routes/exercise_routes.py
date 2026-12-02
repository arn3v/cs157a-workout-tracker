"""Exercise library CRUD, search, filter, and sort routes."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for

from lib.exceptions import DatabaseConstraintError, ValidationError
from lib.repositories import exercises_repo
from src.routes.helpers import login_required

exercise_bp = Blueprint("exercises", __name__, url_prefix="/exercises")


@exercise_bp.route("", methods=["GET", "POST"])
@login_required
def index():
    """List exercises with search/filter/sort and handle creating a new exercise."""
    if request.method == "POST":
        name = request.form.get("name", "")
        muscle_group = request.form.get("muscle_group", "")
        equipment = request.form.get("equipment", "")
        try:
            exercises_repo.create(name, muscle_group, equipment)
            flash(f"Added exercise '{name.strip()}'.", "success")
            return redirect(url_for("exercises.index"))
        except (ValidationError, DatabaseConstraintError) as err:
            flash(str(err), "danger")

    search = (request.args.get("search") or "").strip()
    muscle_group = (request.args.get("muscle_group") or "").strip()
    equipment = (request.args.get("equipment") or "").strip()
    sort_by = (request.args.get("sort_by") or "name_asc").strip()

    exercises = exercises_repo.search_filter_sort(
        search=search,
        muscle_group=muscle_group,
        equipment=equipment,
        sort_by=sort_by,
    )
    options = exercises_repo.list_filter_options()

    # Library-wide totals for the filter chips (unaffected by the active filters).
    if search or muscle_group or equipment:
        library = exercises_repo.search_filter_sort()
    else:
        library = exercises
    group_counts: dict[str, int] = {}
    for row in library:
        group_counts[row["MuscleGroup"]] = group_counts.get(row["MuscleGroup"], 0) + 1

    return render_template(
        "exercises/index.html",
        exercises=exercises,
        total_count=len(library),
        group_counts=group_counts,
        muscle_groups=options["muscle_groups"],
        equipment_list=options["equipment"],
        filters={
            "search": search,
            "muscle_group": muscle_group,
            "equipment": equipment,
            "sort_by": sort_by,
        },
    )


@exercise_bp.route("/<int:exercise_id>/edit", methods=["GET", "POST"])
@login_required
def edit(exercise_id: int):
    """Edit an existing exercise's name, muscle group, and equipment."""
    exercise = exercises_repo.get_by_id(exercise_id)
    if not exercise:
        flash("Exercise not found.", "warning")
        return redirect(url_for("exercises.index"))

    if request.method == "POST":
        name = request.form.get("name", "")
        muscle_group = request.form.get("muscle_group", "")
        equipment = request.form.get("equipment", "")
        try:
            exercises_repo.update(exercise_id, name, muscle_group, equipment)
            flash("Exercise updated.", "success")
            return redirect(url_for("exercises.index"))
        except (ValidationError, DatabaseConstraintError) as err:
            flash(str(err), "danger")
            exercise = {
                "ExerciseID": exercise_id,
                "Name": name,
                "MuscleGroup": muscle_group,
                "Equipment": equipment,
            }

    options = exercises_repo.list_filter_options()
    return render_template(
        "exercises/edit.html",
        exercise=exercise,
        muscle_groups=options["muscle_groups"],
        equipment_list=options["equipment"],
    )


@exercise_bp.route("/<int:exercise_id>/delete", methods=["POST"])
@login_required
def delete(exercise_id: int):
    """Delete an exercise if not referenced by any Sets or PersonalRecords."""
    try:
        deleted = exercises_repo.delete(exercise_id)
        if deleted:
            flash("Exercise deleted.", "success")
        else:
            flash("Exercise not found.", "warning")
    except DatabaseConstraintError as err:
        flash(str(err), "danger")
    return redirect(url_for("exercises.index"))
