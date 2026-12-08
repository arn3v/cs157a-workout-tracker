"""Shared presentation-tier route helpers and session guards."""

from __future__ import annotations

from functools import wraps
import math

from flask import flash, redirect, session, url_for

from lib.repositories import personal_records_repo


def login_required(view_func):
    """Redirect unauthenticated visitors to the login page."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login"))
        return view_func(*args, **kwargs)

    return wrapped


def current_user_id() -> int:
    """Return the authenticated user's UserID from Flask session."""
    return int(session["user_id"])


def parse_optional_int(raw_value: str | None) -> int | None:
    """Parse an optional form/query integer parameter, returning None when blank."""
    clean = (raw_value or "").strip()
    if not clean:
        return None
    try:
        return int(clean)
    except ValueError:
        return None


def parse_optional_float(raw_value: str | None) -> float | None:
    """Parse an optional finite float parameter, returning None when blank or non-finite."""
    clean = (raw_value or "").strip()
    if not clean:
        return None
    try:
        value = float(clean)
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def resolve_pr_exercise_id(
    user_id: int,
    raw_exercise_id: str | None,
    exercises: list[dict],
    current_prs: list[dict] | None = None,
) -> int | None:
    """Choose the requested exercise ID, or default to one with existing PRs."""
    selected = parse_optional_int(raw_exercise_id)
    if selected is not None:
        return selected
    prs = (
        current_prs
        if current_prs is not None
        else personal_records_repo.list_current_best_for_user(user_id)
    )
    if prs:
        return prs[0]["ExerciseID"]
    if exercises:
        return exercises[0]["ExerciseID"]
    return None
