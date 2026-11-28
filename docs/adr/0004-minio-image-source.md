# 4. Dùng image MinIO của Chainguard

Ngày: 2026-11-28

## Trạng thái

Chấp nhận

## Bối cảnh

Spec chỉ định image `minio/minio`. Khi dựng (11/2026), repository `minio/minio` và `minio/mc`
trên Docker Hub **không còn tồn tại** (MinIO ngừng phát hành image cộng đồng), còn `quay.io/minio/*`
yêu cầu đăng nhập. Các lựa chọn còn lại: `cgr.dev/chainguard/minio` (cập nhật liên tục,
có sẵn `mc` và shell), `bitnamilegacy/minio` (đóng băng từ 2025), `pgsty/minio` (fork cộng đồng).

## Quyết định

- Dùng `cgr.dev/chainguard/minio:latest` cho cả service `minio` và container khởi tạo
  `minio-init` (image có sẵn `mc`).
- Tên image có thể ghi đè bằng biến `MINIO_IMAGE` mà không sửa compose.
- Bucket được tạo idempotent bởi `infra/minio-init/create-buckets.sh` và luôn ở chế độ private.

## Hệ quả

- Vẫn là MinIO server, API S3 không đổi; code không bị ảnh hưởng.
- Tag `latest` của Chainguard (bản miễn phí) không pin được theo version; cần tái lập chính
  xác thì pin theo digest `@sha256:...`.
- Production dùng S3 hoặc object storage của bệnh viện, không phụ thuộc image này.
