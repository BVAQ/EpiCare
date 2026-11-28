# 12. Middleware request-context và audit viết dạng ASGI thuần

Ngày: 2026-11-28

## Trạng thái

Chấp nhận

## Bối cảnh

`BaseHTTPMiddleware` của Starlette tiện dùng nhưng chạy endpoint trong task riêng. Vì vậy
contextvars và việc đọc state sau khi response xong không đáng tin, và nó còn có vấn đề với
streaming response.

## Quyết định

- `RequestContextMiddleware` và `AuditMiddleware` viết dạng ASGI thuần.
- `request_id` được bind vào contextvars của structlog **và** lưu vào `scope["state"]`, vì
  handler lỗi 500 chạy trong `ServerErrorMiddleware` (lớp ngoài cùng), bên ngoài middleware của ta.
- `X-Request-ID` từ client chỉ được dùng lại khi là UUID hợp lệ, tránh chèn chuỗi tùy ý vào log.
- `get_current_user` ghi `user_id`/`role` vào `request.state` để audit middleware đọc.

## Hệ quả

- Mọi dòng log trong một request đều có `request_id`.
- `/healthz` và `/readyz` không ghi audit (gọi vài giây một lần, không chạm dữ liệu bệnh nhân).
