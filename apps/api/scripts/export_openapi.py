"""Export the OpenAPI schema without running the server.

    uv run python scripts/export_openapi.py [output-path]

Default output: packages/api-types/openapi.json (committed). Builds the app
object and calls `app.openapi()`; nothing connects to Postgres, Redis or
MinIO (connections are created only in the lifespan, which never runs here),
so CI can call this without any container.
"""

import json
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_OUTPUT = REPO_ROOT / "packages" / "api-types" / "openapi.json"

# Settings refuses to start without these secrets. Their values never appear in
# the schema, so obvious placeholders let the export run on a bare CI runner.
# Real values (from env or .env) still win because setdefault doesn't overwrite.
_PLACEHOLDERS = {
    "DATABASE_URL": "postgresql+asyncpg://openapi:export@localhost:5432/unused",
    "REDIS_URL": "redis://localhost:6379/0",
    "JWT_SECRET": "openapi-export-placeholder",
    "S3_ENDPOINT": "localhost:9000",
    "S3_ACCESS_KEY": "openapi-export",
    "S3_SECRET_KEY": "openapi-export",
    "S3_BUCKET_EEG": "unused",
    "S3_BUCKET_MEDIA": "unused",
}


def render(schema: dict[str, object]) -> str:
    # sort_keys + fixed indent + trailing newline: byte-identical output for an
    # unchanged API, so the CI drift check never fails on noise.
    return json.dumps(schema, sort_keys=True, indent=2, ensure_ascii=False) + "\n"


def main() -> None:
    for key, value in _PLACEHOLDERS.items():
        os.environ.setdefault(key, value)

    # Imported after env setup: building the app reads Settings.
    from epicare_api.core.logging import get_logger
    from epicare_api.main import create_app

    output = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else DEFAULT_OUTPUT
    schema = create_app().openapi()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render(schema), encoding="utf-8", newline="\n")
    get_logger("export_openapi").info(
        "openapi_exported", path=str(output), operations=len(schema.get("paths", {}))
    )


if __name__ == "__main__":
    main()
