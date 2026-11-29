"""Domain and database exceptions for the Workout Tracking Database System."""


class AppError(Exception):
    """Base application exception with a user-safe message."""


class ValidationError(AppError):
    """Raised when user-supplied input fails domain validation."""


class NotFoundError(AppError):
    """Raised when a requested entity does not exist or is not owned by the caller."""


class DatabaseError(AppError):
    """Base database failure surfaced cleanly without exposing raw stack traces."""


class DatabaseConnectionError(DatabaseError):
    """Raised when the MySQL server cannot be reached or authentication fails."""


class DatabaseConstraintError(DatabaseError):
    """Raised when a PK, FK, UNIQUE, CHECK, or NOT NULL constraint is violated."""
