"""Reporting and custom SQL search/filter routes."""

from __future__ import annotations

import textwrap

from flask import Blueprint, render_template, request

from lib import queries
from lib.repositories import (
    exercises_repo,
    personal_records_repo,
    programs_repo,
    reports_repo,
)
from src.routes.helpers import (
    current_user_id,
    login_required,
    parse_optional_float,
    parse_optional_int,
)

report_bp = Blueprint("reports", __name__, url_prefix="/reports")


def _clean_sql(sql_text: str) -> str:
    """Normalize indentation of SQL constants for clean UI inspection."""
    return textwrap.dedent(sql_text).strip()


def _sql_previews() -> dict[str, str]:
    """Source report SQL disclosure previews directly from lib/ so they stay in sync."""
    return {
        "weekly_volume": _clean_sql(queries.REPORT_WEEKLY_VOLUME_BY_MUSCLE),
        "monthly_counts": _clean_sql(queries.REPORT_MONTHLY_WORKOUT_COUNTS),
        "program_workouts": _clean_sql(queries.REPORT_WORKOUTS_BY_PROGRAM),
        "pr_history": _clean_sql(queries.SELECT_PR_HISTORY_FOR_USER_EXERCISE),
        "neglected": _clean_sql(queries.REPORT_NEGLECTED_EXERCISES),
        "custom_search": _clean_sql(reports_repo.CUSTOM_SEARCH_SQL_PREVIEW),
    }


@report_bp.route("")
@login_required
def index():
    """Render training analytics and the custom multi-criteria set search tool."""
    user_id = current_user_id()
    exercises = exercises_repo.search_filter_sort(sort_by="name_asc")
    programs = programs_repo.list_all_with_usage(user_id)
    filter_options = exercises_repo.list_filter_options()

    # Custom set search parameters
    date_from = (request.args.get("date_from") or "").strip()
    date_to = (request.args.get("date_to") or "").strip()
    min_weight = parse_optional_float(request.args.get("min_weight"))
    muscle_group = (request.args.get("muscle_group") or "").strip()
    exercise_query = (request.args.get("exercise_query") or "").strip()
    sort_by = (request.args.get("sort_by") or "weight_desc").strip()

    # Report parameters
    pr_exercise_id = parse_optional_int(request.args.get("pr_exercise_id"))
    if pr_exercise_id is None:
        # Default to an exercise the user actually holds a PR on, when there is one.
        current_prs = personal_records_repo.list_current_best_for_user(user_id)
        if current_prs:
            pr_exercise_id = current_prs[0]["ExerciseID"]
        elif exercises:
            pr_exercise_id = exercises[0]["ExerciseID"]

    program_id = parse_optional_int(request.args.get("program_id"))
    if program_id is None and programs:
        program_id = programs[0]["ProgramID"]

    min_volume = parse_optional_float(request.args.get("min_volume")) or 0.0
    neglected_days = parse_optional_int(request.args.get("neglected_days")) or 21

    custom_sets = reports_repo.custom_search_sets(
        user_id=user_id,
        date_from=date_from,
        date_to=date_to,
        min_weight=min_weight,
        muscle_group=muscle_group,
        exercise_query=exercise_query,
        sort_by=sort_by,
    )
    weekly_volume = reports_repo.weekly_volume_by_muscle(user_id, min_volume=min_volume)
    monthly_counts = reports_repo.monthly_workout_counts(user_id)
    pr_history = (
        personal_records_repo.list_history_for_exercise(user_id, pr_exercise_id)
        if pr_exercise_id
        else []
    )
    program_workouts = (
        reports_repo.workouts_by_program(user_id, program_id) if program_id else []
    )
    neglected = reports_repo.neglected_exercises(user_id, days=neglected_days)

    return render_template(
        "reports/index.html",
        exercises=exercises,
        programs=programs,
        muscle_groups=filter_options["muscle_groups"],
        custom_sets=custom_sets,
        weekly_volume=weekly_volume,
        monthly_counts=monthly_counts,
        pr_history=pr_history,
        program_workouts=program_workouts,
        neglected=neglected,
        sql_previews=_sql_previews(),
        filters={
            "date_from": date_from,
            "date_to": date_to,
            "min_weight": "" if min_weight is None else min_weight,
            "muscle_group": muscle_group,
            "exercise_query": exercise_query,
            "sort_by": sort_by,
            "pr_exercise_id": pr_exercise_id,
            "program_id": program_id,
            "min_volume": min_volume,
            "neglected_days": neglected_days,
        },
    )
