"""
Standard response envelope used across all endpoints.
Every response — success or error — has the same outer shape.
This makes it easy for clients to handle responses predictably.

Success:  {"success": true,  "message": "...", "data": {...}}
Error:    {"success": false, "message": "...", "error_code": "..."}
"""
from typing import Any
from pydantic import BaseModel


class SuccessResponse(BaseModel):
    success: bool = True
    message: str
    data: dict[str, Any] | None = None


class ErrorResponse(BaseModel):
    success: bool = False
    message: str
    error_code: str
    details: Any | None = None


def success(message: str, data: dict | None = None) -> dict:
    return SuccessResponse(message=message, data=data).model_dump()


def error(message: str, error_code: str, details: Any = None) -> dict:
    return ErrorResponse(
        message=message, error_code=error_code, details=details
    ).model_dump()
