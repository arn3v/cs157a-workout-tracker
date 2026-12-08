"""Direct-SQL repository for Users CRUD operations."""

from __future__ import annotations

from lib import queries
from lib.db import get_cursor, transaction
from lib.exceptions import ValidationError


def get_by_email(email: str) -> dict | None:
    """Fetch a single user row (including PasswordHash for auth verification) by email."""
    with get_cursor() as (_, cursor):
        cursor.execute(queries.SELECT_USER_BY_EMAIL, (email.strip().lower(),))
        return cursor.fetchone()


def get_by_id(user_id: int) -> dict | None:
    """Fetch a safe user profile dictionary by UserID."""
    with get_cursor() as (_, cursor):
        cursor.execute(queries.SELECT_USER_BY_ID, (user_id,))
        row = cursor.fetchone()
        if not row:
            return None
        return {
            "UserID": row["UserID"],
            "Name": row["Name"],
            "Email": row["Email"],
        }


def list_all() -> list[dict]:
    """Return all users (UserID, Name, Email) ordered by UserID."""
    with get_cursor() as (_, cursor):
        cursor.execute(queries.SELECT_ALL_USERS)
        return cursor.fetchall()


def create(name: str, email: str, password_hash: str) -> int:
    """Insert a new user into Users and return the generated UserID."""
    clean_name = (name or "").strip()
    clean_email = (email or "").strip().lower()
    if not clean_name or not clean_email or not password_hash:
        raise ValidationError("Name, email, and password hash are required.")
    if len(clean_name) > 100:
        raise ValidationError("Name must be 100 characters or fewer.")
    if len(clean_email) > 255:
        raise ValidationError("Email must be 255 characters or fewer.")

    with transaction() as (_, cursor):
        cursor.execute(queries.INSERT_USER, (clean_name, clean_email, password_hash))
        return int(cursor.lastrowid)


def update_profile(user_id: int, name: str, email: str) -> bool:
    """Update Name and Email for an existing user."""
    clean_name = (name or "").strip()
    clean_email = (email or "").strip().lower()
    if not clean_name:
        raise ValidationError("Name cannot be empty.")
    if len(clean_name) > 100:
        raise ValidationError("Name must be 100 characters or fewer.")
    if not clean_email or "@" not in clean_email:
        raise ValidationError("A valid email address is required.")
    if len(clean_email) > 255:
        raise ValidationError("Email must be 255 characters or fewer.")

    with transaction() as (_, cursor):
        cursor.execute(queries.UPDATE_USER_PROFILE, (clean_name, clean_email, user_id))
        return cursor.rowcount > 0


def delete(user_id: int) -> bool:
    """Delete a user by UserID (fails with DatabaseConstraintError if workouts exist)."""
    with transaction() as (_, cursor):
        cursor.execute(queries.DELETE_USER_BY_ID, (user_id,))
        return cursor.rowcount > 0
