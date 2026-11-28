# Hướng dẫn phát triển

## Thiết lập một lần

```bash
cp .env.example .env
make install                 # uv sync (api, ai) + pnpm install (web)
uvx pre-commit install       # bật hook trước khi commit
make up && make migrate
```

## Quy ước nhánh

- `main`: luôn deploy được; chỉ merge qua Pull Request, CI phải xanh.
- Nhánh làm việc tách từ `main`, đặt tên `<loại>/<mô-tả-ngắn>`:
  `feat/seizure-diary`, `fix/readyz-timeout`, `chore/bump-fastapi`, `docs/adr-audit`.
- Mỗi PR giải quyết một việc; rebase lên `main` trước khi merge (squash merge).

## Quy ước commit: Conventional Commits

```
<type>(<scope>): <mô tả ngắn, thể mệnh lệnh>

<thân: giải thích TẠI SAO, không phải CÁI GÌ>
```

- `type`: `feat`, `fix`, `refactor`, `perf`, `test`, `docs`, `build`, `ci`, `chore`.
- `scope`: `api`, `ai`, `web`, `infra`, `db`, `docs`...
- Thay đổi phá vỡ tương thích: thêm `!` (`feat(api)!: ...`) và đoạn `BREAKING CHANGE:`.

Ví dụ: `feat(api): add seizure event endpoints`, `fix(web): keep token on reload`.

## Thêm một migration

1. Tạo/sửa model trong `apps/api/src/epicare_api/...` (kế thừa `epicare_api.db.base.Base`,
   tên class `PascalCase`, `__tablename__` và tên cột `snake_case`).
2. Import module model đó trong `apps/api/alembic/env.py` để autogenerate nhìn thấy.
3. Stack phải đang chạy (`make up`), rồi:

   ```bash
   make revision m="add patient table"
   ```

4. **Đọc lại file sinh ra** trong `apps/api/alembic/versions/`: autogenerate không nhận ra
   đổi tên cột, enum, dữ liệu; sửa tay nếu cần. Luôn viết `downgrade()`.
5. `make migrate`, rồi `make test` (test suite tự migrate DB `epicare_test`).

## Thêm một endpoint mới

1. Tạo router trong `apps/api/src/epicare_api/api/v1/<module>.py`. Tag phải là một trong
   8 tag khai báo ở `api/openapi.py` (`identity`, `patient`, `medication`, `care-orders`,
   `messaging`, `eeg-ai`, `admin`, `system`); test sẽ fail nếu dùng tag lạ.
   `operationId` tự sinh dạng `{tag}_{tên hàm}`, nên đặt tên hàm rõ nghĩa (`get_patient`,
   `list_seizure_events`) vì đó chính là tên type ở frontend:

   ```python
   router = APIRouter(prefix="/patients", tags=["patient"])

   @router.get("/{patient_id}", response_model=PatientOut)
   async def get_patient(
       patient_id: UUID,
       db: Annotated[AsyncSession, Depends(get_db)],
       user: Annotated[CurrentUser, Depends(require_roles(Role.NEUROLOGIST, Role.NURSE))],
   ) -> PatientOut: ...
   ```

2. Đăng ký trong `api/router.py` (`api_v1_router.include_router(...)`). Response lỗi chung
   (400/401/403/404/409/422/500) được kế thừa từ router gốc; mã riêng thì khai báo thêm qua
   `responses={...}` ở route, FastAPI sẽ gộp chứ không ghi đè.
   Endpoint dùng `get_current_user`/`require_roles` tự được đánh dấu cần `BearerAuth` trên Swagger.
3. `require_roles` chỉ kiểm tra vai trò. Kiểm tra **phạm vi** (khoa, bệnh nhân được phân công)
   phải làm trong service, vì phụ thuộc vào bản ghi cụ thể.
4. Lỗi nghiệp vụ: `raise AppError(code="patient_not_found", message=..., status_code=404)`.
   Không tự dựng JSON lỗi.
5. Viết test trong `apps/api/tests/`, rồi `make gen-api` để cập nhật types cho web,
   commit cả `openapi.json` và `schema.ts`. CI fail nếu hai file này lệch so với code.

## Thử API trên Swagger

`http://localhost:8000/docs` (tắt ở `APP_ENV=production`). Bấm **Authorize**, dán access token
(không kèm `Bearer`); token được giữ khi reload trang. Ở `development`, không có token thì API
dùng user giả `SYSTEM_ADMIN`. Tạo token thử:

```bash
cd apps/api && uv run python -c "from epicare_api.core.config import get_settings; from epicare_api.core.security import create_access_token; from epicare_api.core.roles import Role; print(create_access_token(get_settings(), subject='u-1', role=Role.NEUROLOGIST))"
```

## Thêm một job mới

Mọi job theo khuôn `apps/api/src/epicare_api/jobs/tasks.py::example_task`:

1. Hàm `async def my_job(ctx, *, idempotency_key: str, ...) -> dict`, tham số keyword-only,
   payload JSON được.
2. Bọc phần việc bằng `run_idempotent(...)`: claim key bằng Redis `SET NX` (TTL 24h), lưu
   kết quả để lần gọi trùng trả lại kết quả cũ.
3. Đăng ký vào `WorkerSettings.functions` (`jobs/worker.py` cho job vận hành, hoặc
   `apps/ai/src/epicare_ai/worker.py` cho job AI).
4. Enqueue từ API, dùng chính idempotency key làm `_job_id` để arq tự chống trùng:

   ```python
   await request.app.state.redis.enqueue_job(
       "detect_seizure_segments", _queue_name="epicare:queue:ai", _job_id=key,
       idempotency_key=key, recording_id=str(rec_id), storage_ref=ref,
   )
   ```

5. Job AI: input/output phải khai báo trong `apps/ai/src/epicare_ai/contracts.py`;
   output luôn có `model_version_id`, `generated_at`, `review_status = PENDING`.

## Quy tắc mã nguồn

- Mọi I/O backend là async; thư viện đồng bộ (minio, argon2) thì bọc bằng `asyncio.to_thread`.
- Không `print()`; dùng `get_logger(__name__)` (structlog, JSON).
- Type hint đầy đủ; `mypy --strict` và `tsc --noEmit` không được báo lỗi.
- Comment giải thích **tại sao**. File không quá 300 dòng.
- Quyết định kiến trúc mới thì ghi một ADR trong `docs/adr/`.
