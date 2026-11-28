"""OpenAPI document shaping: tags, operation ids, security schemes."""

from typing import Any

from fastapi import FastAPI
from fastapi.routing import APIRoute

from epicare_api.api.deps import bearer_scheme

# Declaration order = display order in Swagger UI. Business groups come first;
# `system` is last because it matters least to someone learning the API.
# Groups without endpoints yet are declared anyway so the map of the API is
# visible from day one.
OPENAPI_TAGS: list[dict[str, str]] = [
    {"name": "identity", "description": "Tài khoản, vai trò, phiên, phê duyệt quyền truy cập."},
    {
        "name": "patient",
        "description": "Hồ sơ bệnh nhân, liên kết người giám hộ, nhật ký tại nhà.",
    },
    {"name": "medication", "description": "Đơn thuốc, tuân thủ, kế hoạch xử lý cơn."},
    {"name": "care-orders", "description": "Chỉ định điều trị, lịch hẹn, cảnh báo lâm sàng."},
    {"name": "messaging", "description": "Tin nhắn, thông báo, nội dung giáo dục."},
    {"name": "eeg-ai", "description": "Bản ghi EEG, job AI, kết quả chờ bác sĩ duyệt."},
    {"name": "admin", "description": "Quản trị hệ thống, audit, sao lưu, cấu hình."},
    {"name": "system", "description": "Health check, readiness, metadata của API."},
]

TAG_NAMES: frozenset[str] = frozenset(t["name"] for t in OPENAPI_TAGS)


def generate_operation_id(route: APIRoute) -> str:
    """`{tag}_{function name}`, e.g. `system_get_health`.

    FastAPI's default (`get_health_healthz_get`) turns into unreadable names in
    the generated TypeScript client. Tags may contain `-`, which isn't valid in
    identifiers, so it becomes `_`.
    """
    tag = str(route.tags[0]) if route.tags else "untagged"
    return f"{tag}_{route.name}".replace("-", "_").lower()


def register_security_schemes(app: FastAPI) -> None:
    """Always publish BearerAuth in components.securitySchemes.

    FastAPI only emits a scheme once some route depends on it. Publishing it
    unconditionally keeps Swagger's Authorize button present even while no
    protected endpoint exists, and the definition comes from `bearer_scheme`
    itself so it can't drift from what get_current_user actually uses.
    """
    base_openapi = app.openapi

    def openapi() -> dict[str, Any]:
        if app.openapi_schema:
            return app.openapi_schema
        schema = base_openapi()
        schemes = schema.setdefault("components", {}).setdefault("securitySchemes", {})
        schemes.setdefault(
            bearer_scheme.scheme_name,
            bearer_scheme.model.model_dump(by_alias=True, exclude_none=True, mode="json"),
        )
        app.openapi_schema = schema
        return schema

    app.openapi = openapi  # type: ignore[method-assign]  # FastAPI's documented override hook
