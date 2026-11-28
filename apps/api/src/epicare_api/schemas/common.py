from typing import Any

from pydantic import BaseModel, Field


class ErrorBody(BaseModel):
    code: str = Field(description="Stable machine-readable error code, e.g. `not_found`.")
    message: str = Field(description="Human-readable message; do not parse.")
    request_id: str = Field(description="Correlates with server logs and the X-Request-ID header.")
    details: dict[str, Any] = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    """The only error shape the API ever returns."""

    error: ErrorBody


class PageParams(BaseModel):
    page: int = Field(default=1, ge=1)
    # Capped so a single request can't pull an unbounded slice of patient data.
    size: int = Field(default=20, ge=1, le=100)

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.size


class PageMeta(BaseModel):
    page: int
    size: int
    total: int


def _error_example(
    code: str, message: str, details: dict[str, Any] | None = None
) -> dict[str, Any]:
    return {
        "application/json": {
            "example": {
                "error": {
                    "code": code,
                    "message": message,
                    "request_id": "3f2b8c1e-7d4a-4e2b-9c11-5a6f0d2e8b47",
                    "details": details or {},
                }
            }
        }
    }


# Attached once to the root router so every endpoint documents the shared
# envelope. Endpoints add their own codes via `responses=`; FastAPI merges them
# on top of these instead of replacing them.
COMMON_ERROR_RESPONSES: dict[int | str, dict[str, Any]] = {
    400: {
        "model": ErrorResponse,
        "description": "Yêu cầu không hợp lệ về mặt nghiệp vụ.",
        "content": _error_example("bad_request", "Request is not valid for this operation"),
    },
    401: {
        "model": ErrorResponse,
        "description": "Thiếu token, token sai hoặc đã hết hạn.",
        "content": _error_example("unauthorized", "Invalid or expired token"),
    },
    403: {
        "model": ErrorResponse,
        "description": "Vai trò hoặc phạm vi truy cập không cho phép thao tác này.",
        "content": _error_example("forbidden", "Insufficient role for this operation"),
    },
    404: {
        "model": ErrorResponse,
        "description": "Không tìm thấy tài nguyên.",
        "content": _error_example("not_found", "Not Found"),
    },
    409: {
        "model": ErrorResponse,
        "description": "Xung đột với trạng thái hiện tại của tài nguyên.",
        "content": _error_example("conflict", "Resource was modified by another request"),
    },
    422: {
        "model": ErrorResponse,
        "description": "Dữ liệu đầu vào không qua được kiểm tra hợp lệ.",
        "content": _error_example(
            "validation_error",
            "Request validation failed",
            {
                "errors": [
                    {
                        "type": "missing",
                        "loc": ["query", "page"],
                        "msg": "Field required",
                        "input": None,
                    }
                ]
            },
        ),
    },
    500: {
        "model": ErrorResponse,
        "description": "Lỗi hệ thống; tra log theo request_id.",
        "content": _error_example("internal_error", "Internal server error"),
    },
}
