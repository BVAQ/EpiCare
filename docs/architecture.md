# Kiến trúc EpiCare

> Trạng thái: bộ khung kỹ thuật. Chưa có bảng nghiệp vụ nào (mô hình 70 entity / 154 quan hệ
> sẽ được hiện thực dần qua migration).

## Thành phần

```mermaid
flowchart LR
  subgraph Clients
    WEB["Hospital portal<br/>apps/web (React)"]
    MOB["Home app (phụ huynh)<br/>workspace riêng - giai đoạn sau"]
  end

  subgraph Backend
    API["API<br/>apps/api (FastAPI)"]
    AIW["AI worker<br/>apps/ai (arq)"]
    APIW["API worker<br/>(arq, khi có job vận hành)"]
  end

  subgraph Data
    PG[(PostgreSQL 16)]
    RD[(Redis 7<br/>cache + queue)]
    S3[(MinIO / S3<br/>bucket eeg, media)]
  end

  subgraph Hospital
    PACS[[PACS]]
    HIS[[HIS]]
  end

  WEB -- HTTPS/JSON --> API
  MOB -. HTTPS/JSON .-> API
  API --> PG
  API --> RD
  API -- presigned URL --> S3
  RD -- epicare:queue:ai --> AIW
  RD -- epicare:queue:api --> APIW
  AIW -- đọc EDF --> S3
  APIW -- poll studies --> PACS
  APIW -- sync formulary --> HIS
  APIW --> S3
```

**App mobile cho phụ huynh sẽ là một workspace riêng (`apps/mobile/`) ở giai đoạn sau**;
hiện chưa tạo. Nó dùng chung API và `packages/api-types`.

| Thành phần   | Trách nhiệm                                                                 |
| ------------ | --------------------------------------------------------------------------- |
| `api`        | Xác thực, RBAC, nghiệp vụ, audit. Không bao giờ chạy tác vụ nặng trong request. |
| `ai-worker`  | Chạy suy luận AI. Không có HTTP, không ghi vào hồ sơ bệnh nhân.            |
| API worker   | Job vận hành (nạp PACS, đồng bộ HIS). Code sẵn ở `epicare_api.jobs`, chưa có container. |
| PostgreSQL   | Nguồn dữ liệu chuẩn (system of record).                                    |
| Redis        | Hàng đợi arq, khóa idempotency, cache.                                      |
| MinIO/S3     | File EEG (EDF, hàng trăm MB) và video co giật. Truy cập qua presigned URL.  |

## Luồng request

```mermaid
sequenceDiagram
  participant C as Web client
  participant RC as RequestContextMiddleware
  participant A as AuditMiddleware
  participant R as Route + deps
  participant DB as PostgreSQL
  C->>RC: GET /api/v1/... (Bearer, X-Request-ID?)
  RC->>RC: request_id = header hợp lệ hoặc UUID4, bind vào log context
  RC->>A: chuyển tiếp
  A->>R: get_current_user → require_roles → get_db
  R->>DB: truy vấn (AsyncSession, rollback nếu lỗi)
  R-->>A: response hoặc exception → error envelope
  A->>A: log audit (user, method, path, status, thời gian)
  A-->>RC: response
  RC-->>C: response + X-Request-ID
```

- Mọi lỗi có cùng dạng `{"error": {"code", "message", "request_id", "details"}}`.
- Lỗi 500 không trả stack trace; trace đầy đủ nằm trong log, tra theo `request_id`.
- `APP_ENV=development` + không có token → user giả `SYSTEM_ADMIN` (có log warning).
  Ở mọi môi trường khác: 401.
- Audit hiện ghi ra structlog; `persist_audit_event()` sẽ ghi vào bảng `AUDIT_EVENT`
  (append-only) khi bảng đó được tạo.

## Luồng job bất đồng bộ

```mermaid
sequenceDiagram
  participant API
  participant Q as Redis (arq)
  participant W as Worker
  API->>Q: enqueue_job(fn, _job_id=idempotency_key, ...)
  Note over API: trả 202 ngay, không chờ
  Q->>W: giao job (at-least-once)
  W->>Q: SET epicare:idem:...:key NX EX 24h
  alt key đã có kết quả
    W-->>Q: trả lại kết quả cũ, không làm lại
  else claim thành công
    W->>W: thực hiện công việc
    W->>Q: lưu kết quả dưới key
  end
  API->>Q: đọc kết quả / nhận thông báo
```

Hai queue tách biệt (`epicare:queue:api`, `epicare:queue:ai`) để suy luận AI chậm không
làm trễ job vận hành, và mỗi loại worker scale độc lập.

## Luồng nạp EEG từ PACS (thiết kế, chưa cài đặt)

1. Job định kỳ trên API worker gọi `PacsClient.list_new_studies(since=lần_chạy_trước)`.
2. Với mỗi study: enqueue job ingest với `idempotency_key = f"pacs-ingest:{study_uid}"`
   (PACS có thể trả trùng; job phải an toàn khi chạy lại).
3. Job ingest gọi `fetch_study(uid)`, **stream** file EDF vào bucket `S3_BUCKET_EEG`
   (không giữ cả file trong RAM), ghi bản ghi recording vào Postgres, map `patient_external_id`
   (MRN) sang bệnh nhân nội bộ.
4. Enqueue `detect_seizure_segments` lên queue AI với `storage_ref` của file vừa lưu.
5. Kết quả AI lưu ở trạng thái `PENDING`, xuất hiện trong hàng chờ review của bác sĩ.

Hiện có `FakePacsClient` trả dữ liệu tĩnh; đổi sang bản thật qua `PACS_BACKEND`
mà không sửa nơi gọi.

## Ranh giới của AI service

- **Chỉ hỗ trợ, không quyết định.** Worker không có quyền ghi vào hồ sơ bệnh nhân;
  nó chỉ trả output qua kết quả job.
- Mọi output có `model_version_id`, `generated_at`, `review_status = PENDING`
  (schema chỉ cho phép `PENDING`, xem `apps/ai/src/epicare_ai/contracts.py`).
- Output gốc là bất biến (pydantic `frozen`). Quyết định của bác sĩ (chấp nhận/từ chối/
  chỉnh sửa) là **bản ghi riêng** tham chiếu tới output đó.
- Phiên bản model đang dùng do `ModelRegistry` quyết định (hiện đọc env, sau đọc bảng
  `AI_MODEL_VERSION`). Yêu cầu một version không tồn tại thì bị từ chối, không lặng lẽ
  chạy model khác.
- AI chạy hoàn toàn bất đồng bộ; không request API nào chờ AI.

## Bảo mật & tuân thủ (định hướng)

- RBAC hai lớp: vai trò (`require_roles`) và phạm vi (khoa, bệnh nhân được phân công) ở service.
- Audit mọi thao tác đọc/ghi dữ liệu bệnh nhân, append-only.
- Bucket luôn private; client chỉ nhận presigned URL ngắn hạn.
- Mọi cấu hình và secret qua biến môi trường; secret không có giá trị mặc định.
- Quy mô mục tiêu ~50 người dùng đồng thời: một instance API + pool DB 10+10 là đủ.
