"""PlantDoc AI — Common Schemas"""

from typing import Any, Optional
from pydantic import BaseModel


class ErrorResponse(BaseModel):
    """Standard error response format."""
    error: dict[str, Any]

    @classmethod
    def create(
        cls,
        code: str,
        message: str,
        details: Optional[dict] = None,
    ) -> "ErrorResponse":
        return cls(
            error={
                "code": code,
                "message": message,
                "details": details or {},
            }
        )


class PaginatedResponse(BaseModel):
    """Wrapper for paginated list responses."""
    items: list[Any]
    total: int
    page: int
    per_page: int
    pages: int


class MessageResponse(BaseModel):
    message: str
