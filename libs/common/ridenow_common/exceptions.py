class AppException(Exception):
    """Base class for all deliberate, expected application errors.

    Anything raised as an AppException (or subclass) is treated as a
    KNOWN failure mode — e.g. "user not found" — not a bug. These get
    logged at a lower severity and are never emailed/alerted on.
    """

    status_code: int = 500
    error_code: str = "internal_error"

    def __init__(self, message: str, error_code: str | None = None):
        self.message = message
        if error_code:
            self.error_code = error_code
        super().__init__(message)


class NotFoundError(AppException):
    status_code = 404
    error_code = "not_found"


class ValidationError(AppException):
    status_code = 400
    error_code = "validation_error"


class UnauthorizedError(AppException):
    status_code = 401
    error_code = "unauthorized"


class ForbiddenError(AppException):
    status_code = 403
    error_code = "forbidden"


class ConflictError(AppException):
    status_code = 409
    error_code = "conflict"
