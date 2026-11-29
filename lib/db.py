"""Direct MySQL 8.0 connection and transaction management via mysql-connector-python.

No ORM is used: callers open a connection from environment configuration, execute
parameterized SQL on a dictionary cursor, commit or roll back explicitly, and close
both cursor and connection in finally blocks.
"""

from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Iterator

import mysql.connector
from dotenv import load_dotenv
from mysql.connector import errorcode

from lib.exceptions import (
    DatabaseConnectionError,
    DatabaseConstraintError,
    DatabaseError,
)

# Load .env when running locally; in Docker, container environment variables take precedence.
load_dotenv(override=False)

# MySQL errno codes indicating connectivity, server availability, or login issues.
_CONNECTION_ERRNOS = {
    errorcode.CR_CONNECTION_ERROR,
    errorcode.CR_CONN_HOST_ERROR,
    errorcode.CR_UNKNOWN_HOST,
    errorcode.CR_SERVER_GONE_ERROR,
    errorcode.CR_SERVER_LOST,
    errorcode.ER_ACCESS_DENIED_ERROR,
    errorcode.ER_BAD_DB_ERROR,
}

# MySQL errno codes indicating relational constraint violations.
_CONSTRAINT_ERRNOS = {
    errorcode.ER_DUP_ENTRY,
    errorcode.ER_NO_REFERENCED_ROW,
    errorcode.ER_NO_REFERENCED_ROW_2,
    errorcode.ER_ROW_IS_REFERENCED,
    errorcode.ER_ROW_IS_REFERENCED_2,
    errorcode.ER_BAD_NULL_ERROR,
    3819,  # ER_CHECK_CONSTRAINT_VIOLATED (MySQL 8.0.16+)
}


def get_db_config() -> dict:
    """Build MySQL connection configuration from environment variables."""
    port_raw = os.getenv("MYSQL_PORT", "3306")
    try:
        port = int(port_raw)
    except ValueError as exc:
        raise DatabaseConnectionError(
            f"Invalid MYSQL_PORT configuration value: {port_raw!r}"
        ) from exc

    return {
        "host": os.getenv("MYSQL_HOST", "127.0.0.1"),
        "port": port,
        "database": os.getenv("MYSQL_DATABASE", "workout_tracker"),
        "user": os.getenv("MYSQL_USER", "workout_app"),
        "password": os.getenv("MYSQL_PASSWORD", "workout_pass_dev"),
        "connection_timeout": int(os.getenv("MYSQL_CONNECT_TIMEOUT", "5")),
        "autocommit": False,
        "use_pure": True,
    }


def translate_mysql_error(err: mysql.connector.Error) -> DatabaseError:
    """Convert low-level mysql-connector errors into clear domain exceptions."""
    errno = getattr(err, "errno", None)
    msg = str(err)

    if isinstance(err, mysql.connector.InterfaceError) or errno in _CONNECTION_ERRNOS:
        return DatabaseConnectionError(
            "Unable to connect to the MySQL database server. "
            "Verify MySQL is running and your .env connection settings are correct."
        )

    if errno == errorcode.ER_DUP_ENTRY:
        if "uq_users_email" in msg:
            return DatabaseConstraintError("An account with that email address already exists.")
        if "uq_exercises_name_equipment" in msg:
            return DatabaseConstraintError(
                "An exercise with that name and equipment already exists."
            )
        if "uq_programs_name" in msg:
            return DatabaseConstraintError("A program with that name already exists.")
        if "uq_sets_workout_exercise_setnum" in msg:
            return DatabaseConstraintError(
                "That set number already exists for this exercise in the workout."
            )
        return DatabaseConstraintError("Duplicate record violates a uniqueness constraint.")

    if errno in (errorcode.ER_ROW_IS_REFERENCED, errorcode.ER_ROW_IS_REFERENCED_2):
        return DatabaseConstraintError(
            "Cannot delete this record because existing workouts, sets, or PRs reference it."
        )

    if errno in (errorcode.ER_NO_REFERENCED_ROW, errorcode.ER_NO_REFERENCED_ROW_2):
        return DatabaseConstraintError(
            "Referenced user, program, workout, or exercise does not exist."
        )

    if errno == 3819:
        return DatabaseConstraintError(
            "Input violated a database CHECK constraint (values must be valid and positive)."
        )

    if errno == errorcode.ER_BAD_NULL_ERROR or errno in _CONSTRAINT_ERRNOS:
        return DatabaseConstraintError(
            "Input violated a required database NOT NULL or integrity constraint."
        )

    return DatabaseError("A database operation failed. Please verify your input and try again.")


def open_connection():
    """Open a single direct mysql-connector-python connection."""
    config = get_db_config()
    try:
        return mysql.connector.connect(**config)
    except mysql.connector.Error as err:
        raise translate_mysql_error(err) from err


@contextmanager
def get_cursor(dictionary: bool = True) -> Iterator[tuple]:
    """Context manager for read-oriented queries; closes cursor and connection cleanly."""
    conn = open_connection()
    cursor = conn.cursor(dictionary=dictionary)
    try:
        yield conn, cursor
    except mysql.connector.Error as err:
        raise translate_mysql_error(err) from err
    finally:
        cursor.close()
        if conn.is_connected():
            conn.close()


@contextmanager
def transaction(dictionary: bool = True) -> Iterator[tuple]:
    """Context manager executing all statements in one atomic transaction."""
    conn = open_connection()
    cursor = conn.cursor(dictionary=dictionary)
    try:
        yield conn, cursor
        conn.commit()
    except mysql.connector.Error as err:
        try:
            conn.rollback()
        except mysql.connector.Error:
            pass
        raise translate_mysql_error(err) from err
    except Exception:
        try:
            conn.rollback()
        except mysql.connector.Error:
            pass
        raise
    finally:
        cursor.close()
        if conn.is_connected():
            conn.close()


def check_connection() -> bool:
    """Verify MySQL connectivity with a lightweight SELECT 1 query."""
    with get_cursor(dictionary=False) as (_, cursor):
        cursor.execute("SELECT 1")
        row = cursor.fetchone()
        return bool(row and row[0] == 1)
