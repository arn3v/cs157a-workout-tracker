"""Authentication routes: login, registration, and logout."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from lib import auth
from lib.exceptions import DatabaseConstraintError, ValidationError

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Render login form and authenticate credentials against Users."""
    if "user_id" in session:
        return redirect(url_for("main.dashboard"))

    email_value = ""
    if request.method == "POST":
        email_value = (request.form.get("email") or "").strip()
        password = request.form.get("password") or ""
        user = auth.authenticate_user(email_value, password)
        if user:
            session.clear()
            session["user_id"] = user["UserID"]
            session["user_name"] = user["Name"]
            session["user_email"] = user["Email"]
            flash(f"Welcome back, {user['Name']}.", "success")
            return redirect(url_for("main.dashboard"))
        flash("Invalid email or password.", "danger")

    return render_template("auth/login.html", email=email_value)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Register a new lifter account with a hashed password."""
    if "user_id" in session:
        return redirect(url_for("main.dashboard"))

    name_value = ""
    email_value = ""
    if request.method == "POST":
        name_value = (request.form.get("name") or "").strip()
        email_value = (request.form.get("email") or "").strip()
        password = request.form.get("password") or ""
        try:
            user = auth.register_user(name_value, email_value, password)
            session.clear()
            session["user_id"] = user["UserID"]
            session["user_name"] = user["Name"]
            session["user_email"] = user["Email"]
            flash("Account created and signed in.", "success")
            return redirect(url_for("main.dashboard"))
        except (ValidationError, DatabaseConstraintError) as err:
            flash(str(err), "danger")

    return render_template("auth/register.html", name=name_value, email=email_value)


@auth_bp.route("/logout", methods=["POST", "GET"])
def logout():
    """Clear the current user session."""
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
