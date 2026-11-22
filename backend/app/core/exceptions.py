"""PlantDoc AI — Custom Exceptions

Structured error handling with consistent error response format.
"""

from typing import Any, Optional


class PlantDocError(Exception):
    """Base exception for all PlantDoc AI errors."""

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        details: Optional[dict[str, Any]] = None,
    ):
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(message)


class AuthenticationError(PlantDocError):
    def __init__(self, message: str = "Authentication failed"):
        super().__init__(
            code="AUTHENTICATION_FAILED",
            message=message,
            status_code=401,
        )


class AuthorizationError(PlantDocError):
    def __init__(self, message: str = "Insufficient permissions"):
        super().__init__(
            code="AUTHORIZATION_FAILED",
            message=message,
            status_code=403,
        )


class NotFoundError(PlantDocError):
    def __init__(self, resource: str, identifier: str = ""):
        detail = f"{resource} not found"
        if identifier:
            detail = f"{resource} '{identifier}' not found"
        super().__init__(
            code="NOT_FOUND",
            message=detail,
            status_code=404,
        )


class ValidationError(PlantDocError):
    def __init__(self, message: str, details: Optional[dict] = None):
        super().__init__(
            code="VALIDATION_ERROR",
            message=message,
            status_code=422,
            details=details,
        )


class ImageValidationError(PlantDocError):
    def __init__(self, message: str, details: Optional[dict] = None):
        super().__init__(
            code="INVALID_IMAGE",
            message=message,
            status_code=422,
            details=details,
        )


class ModelUnavailableError(PlantDocError):
    def __init__(self, message: str = "The diagnostic model is currently unavailable"):
        super().__init__(
            code="MODEL_UNAVAILABLE",
            message=message,
            status_code=503,
        )


class DuplicateError(PlantDocError):
    def __init__(self, resource: str, field: str):
        super().__init__(
            code="DUPLICATE",
            message=f"{resource} with this {field} already exists",
            status_code=409,
        )
