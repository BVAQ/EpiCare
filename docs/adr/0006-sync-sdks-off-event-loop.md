# 6. Bọc SDK đồng bộ bằng `asyncio.to_thread`

Ngày: 2026-11-28

## Trạng thái

Chấp nhận

## Bối cảnh

Ràng buộc: mọi I/O backend phải async, không gọi hàm blocking trong event loop. SDK chính
thức `minio` là đồng bộ; `argon2-cffi` tốn CPU (hàng chục ms mỗi lần hash).

## Quyết định

- `MinioStorage` dùng SDK `minio` chính thức, mỗi lời gọi chạy qua `asyncio.to_thread`.
- `hash_password` / `verify_password` chạy argon2 qua `asyncio.to_thread`.
- Không dùng `aioboto3`/`miniopy-async`: type hint yếu (khó qua mypy strict) và ít người dùng
  hơn SDK chính thức.

## Hệ quả

- Event loop không bị chặn; thread pool mặc định đủ cho ~50 người dùng đồng thời.
- File EEG lớn sau này phải upload kiểu stream/multipart, không truyền `bytes` cả file.
