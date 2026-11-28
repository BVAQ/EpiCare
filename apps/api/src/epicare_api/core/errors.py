from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from epicare_api.core.logging import REQUEST_ID_HEADER, get_logger, get_request_id
from epicare_api.schemas.common import ErrorBody, ErrorResponse

log = get_logger(__name__)


class AppError(Exception):
    """Raise for expected domain errors; carries a stable machine-readable code
    so clients never have to parse human-readable messages."""

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}


def _request_id(request: Request) -> str:
    rid = get_request_id() or getattr(request.state, "request_id", None)
    return rid if isinstance(rid, str) else ""


def error_response(
    request: Request,
    status_code: int,
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    request_id = _request_id(request)
    body = ErrorResponse(
        error=ErrorBody(code=code, message=message, request_id=request_id, details=details or {})
    )
    merged = {**(headers or {}), REQUEST_ID_HEADER: request_id}
    return JSONResponse(
        status_code=status_code, content=jsonable_encoder(body.model_dump()), headers=merged
    )


def _status_code_slug(status_code: int) -> str:
    try:
        return HTTPStatus(status_code).name.lower()
    except ValueError:
        return "http_error"


async def _app_error_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AppError)
    return error_response(request, exc.status_code, exc.code, exc.message, exc.details)


async def _http_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    message = exc.detail if isinstance(exc.detail, str) else HTTPStatus(exc.status_code).phrase
    details: dict[str, Any] = {} if isinstance(exc.detail, str) else {"detail": exc.detail}
    return error_response(
        request,
        exc.status_code,
        _status_code_slug(exc.status_code),
        message,
        details,
        headers=dict(exc.headers) if exc.headers else None,
    )


async def _validation_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    return error_response(
        request,
        422,
        "validation_error",
        "Request validation failed",
        {"errors": jsonable_encoder(exc.errors())},
    )


async def _unhandled_handler(request: Request, exc: Exception) -> JSONResponse:
    # Full traceback goes to logs only; clients get an opaque id they can quote to support.
    log.exception(
        "unhandled_exception",
        request_id=_request_id(request),
        method=request.method,
        path=request.url.path,
    )
    return error_response(request, 500, "internal_error", "Internal server error")


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _app_error_handler)
    app.add_exception_handler(StarletteHTTPException, _http_exception_handler)
    app.add_exception_handler(RequestValidationError, _validation_handler)
    app.add_exception_handler(Exception, _unhandled_handler)
