"""Authentication and password hashing helpers using Werkzeug security."""

from __future__ import annotations

from werkzeug.security import check_password_hash, generate_password_hash

from lib.exceptions import ValidationError
from lib.repositories import users_repo


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using PBKDF2-SHA256."""
    return generate_password_hash(plain_password, method="pbkdf2:sha256")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored Werkzeug password hash."""
    return check_password_hash(password_hash, plain_password)


def register_user(name: str, email: str, password: str) -> dict:
    """Validate inputs, hash password, and create a new user account."""
    clean_name = (name or "").strip()
    clean_email = (email or "").strip().lower()
    if not clean_name:
        raise ValidationError("Name is required.")
    if not clean_email or "@" not in clean_email:
        raise ValidationError("A valid email address is required.")
    if not password or len(password) < 6:
        raise ValidationError("Password must be at least 6 characters.")

    password_hash = hash_password(password)
    user_id = users_repo.create(clean_name, clean_email, password_hash)
    return {"UserID": user_id, "Name": clean_name, "Email": clean_email}


def authenticate_user(email: str, password: str) -> dict | None:
    """Return safe user profile dict if credentials are valid, otherwise None."""
    clean_email = (email or "").strip().lower()
    if not clean_email or not password:
        return None

    user = users_repo.get_by_email(clean_email)
    if not user:
        return None
    if not verify_password(password, user["PasswordHash"]):
        return None

    return {
        "UserID": user["UserID"],
        "Name": user["Name"],
        "Email": user["Email"],
    }
