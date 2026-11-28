# 3. Cấu hình qua env, `.env` hướng tới host, compose ghi đè hostname

Ngày: 2026-11-28

## Trạng thái

Chấp nhận

## Bối cảnh

Cần một file `.env` duy nhất dùng được cho cả hai cách chạy: tiến trình trên máy host
(test, `make revision`, `uv run uvicorn`) và container trong compose.

## Quyết định

- `.env.example` chứa URL hướng tới **localhost** (`DATABASE_URL=...@localhost:5432/...`).
- `infra/compose.yaml` ghi đè `DATABASE_URL`, `REDIS_URL`, `S3_ENDPOINT` bằng tên service
  (`postgres`, `redis`, `minio`) cho container api và ai-worker.
- `Settings` (pydantic-settings) đọc env var, sau đó `.env` ở thư mục hiện tại hoặc `../../.env`.
  Secret (`DATABASE_URL`, `JWT_SECRET`, `S3_*_KEY`) **không có giá trị mặc định**: thiếu là
  không khởi động được.
- Thêm các biến ngoài spec nhưng cần thiết: `TEST_DATABASE_URL`, `S3_SECURE`, `S3_REGION`,
  `STORAGE_BACKEND`, `PACS_BACKEND`, `HIS_BACKEND`, `GIT_COMMIT_SHA`, `AI_MODEL_*`,
  `API_PORT`, `WEB_PORT`.

## Hệ quả

- `cp .env.example .env` là chạy được ngay.
- Giá trị trong `.env.example` là placeholder cho dev, không phải secret thật; môi trường thật
  dùng secret manager.
