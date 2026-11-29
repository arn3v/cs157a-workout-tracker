"""Shared presentation-tier route helpers and session guards."""

from __future__ import annotations

from functools import wraps

from flask import flash, redirect, session, url_for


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
    """Parse an optional form/query float parameter, returning None when blank."""
    clean = (raw_value or "").strip()
    if not clean:
        return None
    try:
        return float(clean)
    except ValueError:
        return None
