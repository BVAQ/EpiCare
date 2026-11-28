# 11. Playwright chạy riêng bằng `make test-e2e`

Ngày: 2026-11-28

## Trạng thái

Chấp nhận

## Bối cảnh

Spec yêu cầu một Playwright smoke test, nhưng job CI frontend chỉ liệt kê eslint, tsc,
vitest, build. Playwright cần tải trình duyệt (~150 MB).

## Quyết định

- `make test` = pytest (api, ai) + vitest. `make test-e2e` chạy Playwright.
- Playwright tự bật Vite dev server, hoặc dùng lại container `web` nếu nó đang chạy ở 5173.
- Chưa đưa e2e vào CI; thêm job riêng khi có luồng nghiệp vụ đáng test end-to-end.

## Hệ quả

- `make test` nhanh và không cần trình duyệt.
- Smoke test có thể hỏng mà CI không phát hiện; chấp nhận được ở giai đoạn khung.
