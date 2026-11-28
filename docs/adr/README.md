# Architecture Decision Records

Mẫu: Michael Nygard. Thêm ADR mới bằng cách sao chép file gần nhất và tăng số.

| # | Quyết định |
|---|---|
| [0001](0001-record-architecture-decisions.md) | Ghi lại các quyết định kiến trúc |
| [0002](0002-monorepo-independent-projects.md) | Monorepo với các project độc lập, không dùng JS workspace |
| [0003](0003-configuration-and-env.md) | Cấu hình qua env, `.env` hướng tới host, compose ghi đè hostname |
| [0004](0004-minio-image-source.md) | Dùng image MinIO của Chainguard |
| [0005](0005-integration-tests-against-real-services.md) | Test tích hợp chạy trên Postgres/Redis thật, không dùng testcontainers |
| [0006](0006-sync-sdks-off-event-loop.md) | Bọc SDK đồng bộ bằng `asyncio.to_thread` |
| [0007](0007-job-queues-and-idempotency.md) | Hai queue arq và idempotency bằng Redis `SET NX` |
| [0008](0008-committed-api-contract.md) | Commit OpenAPI schema và TypeScript types sinh ra |
| [0009](0009-toolchain-version-pins.md) | Pin phiên bản công cụ frontend |
| [0010](0010-dev-auth-placeholder.md) | Đăng nhập giả lập ở giai đoạn khung |
| [0011](0011-e2e-outside-default-test.md) | Playwright chạy riêng bằng `make test-e2e` |
| [0012](0012-pure-asgi-middleware.md) | Middleware request-context và audit viết dạng ASGI thuần |
| [0013](0013-openapi-documentation.md) | Tài liệu OpenAPI/Swagger dùng được thật |
