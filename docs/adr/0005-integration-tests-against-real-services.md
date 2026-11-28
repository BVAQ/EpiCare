# 5. Test tích hợp chạy trên Postgres/Redis thật, không dùng testcontainers

Ngày: 2026-11-28

## Trạng thái

Chấp nhận

## Bối cảnh

Spec ghi "db test container" trong `conftest.py`. Có hai cách: thư viện testcontainers
tự bật container trong test, hoặc dùng các service đã có (compose khi dev, service container
của GitHub Actions khi CI).

## Quyết định

- Test dùng Postgres + Redis thật từ `make up` (local) hoặc service container (CI).
- DB riêng `epicare_test` (tạo bởi `infra/init-db/01-init.sql`), chọn qua `TEST_DATABASE_URL`.
- `conftest.py` chạy `alembic upgrade head` lên DB test ở đầu phiên, nên mỗi lần chạy test
  cũng là một lần kiểm tra migration.
- Test chạy với `APP_ENV=test` (tắt đường tắt dev auth) và `STORAGE_BACKEND=memory`.

## Hệ quả

- Không cần Docker-in-Docker hay quyền Docker socket trong CI; test nhanh hơn.
- `make test` yêu cầu stack đang chạy; README ghi rõ điều này.
- Init script chỉ chạy khi volume postgres rỗng; với volume cũ thì tạo `epicare_test` bằng
  tay hoặc `docker compose down -v`.
