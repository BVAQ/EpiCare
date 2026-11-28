# 13. Tài liệu OpenAPI/Swagger dùng được thật

Ngày: 2026-11-28

## Trạng thái

Chấp nhận. Thay thế một phần [0008](0008-committed-api-contract.md): `ErrorResponse` giờ khai báo ở
router gốc thay vì router v1, và `openapi.json` được xuất bằng `apps/api/scripts/export_openapi.py`.

## Bối cảnh

Swagger trước đó chỉ "hiện ra được": không có nút Authorize, không thấy error envelope, tên
`operationId` dài (`get_meta_api_v1_meta_get`) làm type ở frontend khó đọc, và tài liệu bật ở mọi
môi trường kể cả production.

## Quyết định

- **Bật/tắt theo môi trường:** `/docs`, `/redoc`, `/openapi.json` tắt khi `APP_ENV=production`
  (giảm bề mặt tấn công của hệ thống y tế), bật ở development/staging/test.
- **Security scheme:** `bearer_scheme = HTTPBearer(scheme_name="BearerAuth", auto_error=False)`
  trong `api/deps.py`; `get_current_user` nhận credentials qua `Security(bearer_scheme)`.
  `auto_error=False` là bắt buộc để giữ đường tắt dev (ADR 0010).
- **Scheme luôn có trong schema:** FastAPI chỉ sinh `securitySchemes` khi có route dùng scheme,
  mà hiện chưa có endpoint cần quyền. `register_security_schemes()` (`api/openapi.py`) luôn đưa
  `BearerAuth` vào `components`, lấy định nghĩa từ chính `bearer_scheme` nên không thể lệch.
- **Auth tùy chọn trên `/api/v1/meta`:** khai báo `security: [{}, {"BearerAuth": []}]` (ẩn danh
  hoặc có token). Swagger chỉ gắn header `Authorization` cho operation có khai báo security, nên
  đây là chỗ thử được luồng Authorize cho đến khi có endpoint nghiệp vụ. Hành vi của endpoint
  không đổi: vẫn công khai, token không được đọc.
- **Lỗi chung:** `COMMON_ERROR_RESPONSES` (400/401/403/404/409/422/500, mô tả tiếng Việt, có ví dụ)
  gắn ở router gốc `api_router`, nên mọi endpoint, kể cả `/healthz` và `/readyz`, đều kế thừa. Route
  khai báo mã riêng (vd. 503 của `/readyz`) được FastAPI gộp thêm.
- **Tag:** 8 nhóm cố định, `system` đặt cuối; 3 endpoint hiện có dùng tag `system`.
- **operationId:** `{tag}_{tên hàm}`, `-` thành `_` (vd. `care-orders` → `care_orders_...`). Các hàm
  route được đổi tên cho rõ: `healthz` → `get_health`, `readyz` → `get_readiness`.
- **Xuất offline ổn định:** script dựng app rồi gọi `app.openapi()`, không chạy lifespan nên không
  kết nối Postgres/Redis/MinIO; secret thiếu được điền placeholder (không xuất hiện trong schema).
  `sort_keys=True`, `indent=2`, newline cuối, ghi LF. CI chạy `make openapi` rồi
  `git diff --exit-code`; job frontend cũng kiểm tra `schema.ts` theo cách tương tự.

## Hệ quả

- Người mới mở `/docs` thấy bản đồ API đầy đủ, thử được endpoint với token.
- `servers` lấy từ settings (`OPENAPI_LOCAL_URL`, `OPENAPI_STAGING_URL`) và nằm trong file
  commit; đổi giá trị ở máy local sẽ tạo diff, nên chỉ đổi ở môi trường deploy.
- Mỗi endpoint mới phải dùng một trong 8 tag và có tên hàm rõ nghĩa; test `test_openapi.py` kiểm tra.
- Thứ tự key trong `openapi.json` giờ là alphabet thay vì thứ tự khai báo; chỉ ảnh hưởng người đọc
  file thô, không ảnh hưởng Swagger hay type sinh ra.
