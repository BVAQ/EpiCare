import time
from datetime import UTC, datetime
from typing import Any

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from epicare_api.core.logging import get_logger

log = get_logger("epicare.audit")

# Liveness/readiness probes hit every few seconds and touch no patient data;
# logging them would drown the audit trail.
_SKIP_PATHS = frozenset({"/healthz", "/readyz"})


class AuditMiddleware:
    """Records who did what, when, and with what outcome for every request.

    Pure ASGI so it can read `scope["state"]["user_id"]`, which the
    `get_current_user` dependency writes after authentication.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"] in _SKIP_PATHS:
            await self.app(scope, receive, send)
            return

        started_at = datetime.now(UTC)
        t0 = time.perf_counter()
        status_code = 500  # if the app crashes before responding, that's what the client sees

        async def capture_status(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, capture_status)
        finally:
            state: dict[str, Any] = scope.get("state", {})
            log.info(
                "audit",
                occurred_at=started_at.isoformat(),
                user_id=state.get("user_id"),
                role=state.get("role"),
                method=scope["method"],
                path=scope["path"],
                status_code=status_code,
                duration_ms=round((time.perf_counter() - t0) * 1000, 2),
                client_ip=(scope.get("client") or (None,))[0],
            )


async def persist_audit_event(
    *,
    occurred_at: datetime,
    request_id: str,
    user_id: str | None,
    action: str,
    resource_type: str | None,
    resource_id: str | None,
    status_code: int,
    metadata: dict[str, Any] | None = None,
) -> None:
    """Append-only write to the AUDIT_EVENT table.

    Not implemented yet: the AUDIT_EVENT table is part of the domain schema,
    which is out of scope for the scaffolding phase. When implementing:
    - insert only (DB role has no UPDATE/DELETE grant on the table),
    - run in a separate transaction from the business write so a rollback of
      the business change still leaves the audit record,
    - record patient-data READS too, not only writes.
    """
    raise NotImplementedError("AUDIT_EVENT table not created yet; see docstring")
