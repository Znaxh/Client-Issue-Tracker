"""Domain-level exceptions.

These are raised by services / repositories and translated into HTTP
responses by handlers in :mod:`app.main`.
"""

from __future__ import annotations


class DomainError(Exception):
    """Base class for application-level errors."""

    code: str = "domain_error"
    status_code: int = 400

    def __init__(self, message: str | None = None) -> None:
        super().__init__(message or self.code)
        self.message = message or self.code


class NotFoundError(DomainError):
    code = "not_found"
    status_code = 404


class ConflictError(DomainError):
    code = "conflict"
    status_code = 409


class ValidationError(DomainError):
    code = "validation_error"
    status_code = 422


class InvalidTransitionError(DomainError):
    code = "invalid_transition"
    status_code = 409
