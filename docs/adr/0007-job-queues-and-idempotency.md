# 7. Hai queue arq và idempotency bằng Redis `SET NX`

Ngày: 2026-11-28

## Trạng thái

Chấp nhận

## Bối cảnh

arq giao job theo kiểu at-least-once: có retry khi lỗi, và có thể bị enqueue trùng. Job AI
chậm không được làm trễ job vận hành.

## Quyết định

- Queue `epicare:queue:api` (job vận hành) và `epicare:queue:ai` (AI worker) tách riêng.
- Mỗi job nhận `idempotency_key`. Trước khi chạy: `SET epicare:idem:<task>:<key> NX EX 86400`.
  Key đã có kết quả thì trả lại kết quả cũ; đang chạy thì bỏ qua; job lỗi thì xóa key để
  lần retry chạy lại thật.
- Khi enqueue, dùng chính idempotency key làm `_job_id` để arq chặn trùng ngay từ hàng đợi.
- Container `api-worker` chưa có trong compose (spec cố định 6 service, chưa có job thật);
  thêm khi có job vận hành đầu tiên.

## Hệ quả

- Retry an toàn; kết quả giữ 24h.
- Job phải trả về dict JSON-serializable.
