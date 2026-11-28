# 8. Commit OpenAPI schema và TypeScript types sinh ra

Ngày: 2026-11-28

## Trạng thái

Chấp nhận

## Bối cảnh

Web cần type của API. Có thể sinh type lúc build (cần backend chạy) hoặc commit file sinh ra.

## Quyết định

- Commit `packages/api-types/openapi.json` (xuất bởi `make openapi`) và
  `packages/api-types/src/schema.ts` (sinh bởi `openapi-typescript`, format bằng prettier).
- `apps/web/src/types/role.ts` có kiểm tra kiểu lúc compile: danh sách vai trò phía web phải
  khớp enum `Role` trong OpenAPI; lệch là `tsc` báo lỗi.
- `/api/v1/meta` trả danh sách vai trò để enum `Role` có mặt trong schema.
- Router v1 khai báo `ErrorResponse` cho 401/403/422/500 để type lỗi có trong schema.

## Hệ quả

- CI frontend không cần backend; thay đổi hợp đồng API hiện rõ trong diff của PR.
- Người sửa API phải nhớ `make gen-api`. Nếu quên, type sẽ cũ, nhưng lệch vai trò vẫn bị `tsc` bắt.
