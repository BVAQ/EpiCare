# EpiCare

EpiCare là nền tảng y tế số theo dõi **bệnh động kinh ở trẻ em** theo chiều dọc.
Hệ thống nối phụ huynh/người giám hộ (ứng dụng mobile, giai đoạn sau) với đội ngũ y tế
tại bệnh viện (cổng web). EEG được nạp tự động từ PACS, danh mục thuốc đồng bộ từ HIS,
và AI chỉ đưa ra gợi ý: mọi kết quả AI phải được bác sĩ xác nhận trước khi vào hồ sơ.
Repo này hiện chỉ chứa **bộ khung kỹ thuật**, chưa có nghiệp vụ.

| Thư mục            | Nội dung                                                      |
| ------------------ | ------------------------------------------------------------- |
| `apps/api`         | Backend FastAPI (Python 3.12, async)                          |
| `apps/ai`          | AI worker (arq), chạy các tác vụ AI bất đồng bộ               |
| `apps/web`         | Cổng bệnh viện (React 18 + Vite + TypeScript)                 |
| `packages/api-types` | OpenAPI schema và TypeScript types sinh tự động             |
| `infra`            | Docker Compose, Dockerfile, script khởi tạo                   |
| `docs`             | Kiến trúc, quy trình phát triển, ADR                          |

## Yêu cầu môi trường

| Công cụ                 | Phiên bản     | Dùng cho                               |
| ----------------------- | ------------- | -------------------------------------- |
| Docker + Compose v2     | Docker 24+    | `make up` (bắt buộc)                   |
| GNU make                | 4.x           | mọi lệnh `make` (Windows: chạy trong Git Bash) |
| uv                      | 0.5+          | test/lint Python, `make revision`, `make openapi` |
| Node.js + pnpm          | Node 20.19+, pnpm 9 | test/lint frontend (`corepack enable`) |

Các cổng cần trống: `5432`, `6379`, `9000`, `9001`, `8000`, `5173`.

## Chạy lần đầu

```bash
git clone https://github.com/BVAQ/EpiCare.git
cd EpiCare
cp .env.example .env
make up          # build + chạy 6 service, chờ đến khi tất cả healthy
make migrate     # alembic upgrade head
```

Mở <http://localhost:5173> → trang đăng nhập → bấm **Đăng nhập** → trang chủ.

Các địa chỉ khác:

- API docs (Swagger): <http://localhost:8000/docs>
- Health: <http://localhost:8000/healthz>, <http://localhost:8000/readyz>
- MinIO console: <http://localhost:9001> (user/pass = `S3_ACCESS_KEY` / `S3_SECRET_KEY` trong `.env`)

## Chạy test và lint (trên máy host)

```bash
make install     # một lần: uv sync cho api + ai, pnpm install cho web
make test        # pytest (api, ai) + vitest; cần stack đang chạy (make up)
make lint        # ruff, mypy strict, eslint, prettier, tsc
pnpm -C apps/web exec playwright install chromium   # một lần
make test-e2e    # Playwright smoke test
```

## Lệnh thường dùng

| Lệnh                     | Tác dụng                                             |
| ------------------------ | ---------------------------------------------------- |
| `make up` / `make down`  | Bật / tắt stack (giữ dữ liệu volume)                 |
| `make logs`              | Theo dõi log mọi service                             |
| `make migrate`           | Áp dụng migration                                    |
| `make revision m="..."`  | Tạo migration mới (autogenerate)                     |
| `make openapi`           | Xuất `packages/api-types/openapi.json`               |
| `make gen-api`           | Xuất OpenAPI + sinh lại TypeScript types             |
| `make fmt`               | Tự format + sửa lỗi lint                             |
| `make seed`              | Nạp dữ liệu mẫu (hiện chưa có gì)                    |

Xem thêm: [docs/development.md](docs/development.md) · [docs/architecture.md](docs/architecture.md) · [docs/adr/](docs/adr/)

## Bảo mật

Không commit `.env` hay bất kỳ secret nào (pre-commit đã chặn). Giá trị trong `.env.example`
chỉ dành cho máy dev.
