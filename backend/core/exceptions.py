"""Domain exceptions and consistent JSON exception handlers."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class PlannerError(Exception):
    status_code: int = 400
    code: str = "PLANNER_ERROR"

    def __init__(self, message: str, *, code: str | None = None, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        if code:
            self.code = code
        if status_code:
            self.status_code = status_code


class NotFoundError(PlannerError):
    status_code = 404
    code = "NOT_FOUND"


class ValidationRuleError(PlannerError):
    status_code = 422
    code = "VALIDATION_RULE_ERROR"


class SafetyGateError(PlannerError):
    status_code = 409
    code = "SAFETY_GATE_ACTIVE"


def _error_payload(request: Request, code: str, message: str, details=None) -> dict:
    payload = {
        "error": {
            "code": code,
            "message": message,
            "request_id": getattr(request.state, "request_id", None),
        }
    }
    if details is not None:
        payload["error"]["details"] = details
    return payload


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(PlannerError)
    async def handle_planner_error(request: Request, exc: PlannerError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(request, exc.code, exc.message),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=_error_payload(
                request,
                "REQUEST_VALIDATION_ERROR",
                "Request validation failed.",
                details=exc.errors(),
            ),
        )
