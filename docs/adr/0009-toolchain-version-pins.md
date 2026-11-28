# 9. Pin phiên bản công cụ frontend

Ngày: 2026-11-28

## Trạng thái

Chấp nhận

## Bối cảnh

Spec chốt React 18, React Router v6, TanStack Query v5. Khi cài (11/2026), bản mới nhất của
một số công cụ không tương thích với hệ sinh thái hoặc với nhau.

## Quyết định

- **TypeScript 5.x**, không phải 7.x: `typescript-eslint` và `openapi-typescript` chưa hỗ trợ TS 7.
- **Tailwind CSS 3.x**: spec yêu cầu `tailwind.config.ts`, là mô hình cấu hình của v3
  (v4 bỏ file config JS/TS).
- **Zod 3.x**, dùng cùng `@hookform/resolvers`.
- **Node 20** đúng như spec (`node:20-alpine`, CI Node 20). Vì vậy giữ các công cụ test ở bản
  cuối còn hỗ trợ Node 20: **vitest 4.x** (vitest 5 cần Node ≥ 22.12), **jsdom 29.x**
  (jsdom 30+ cần Node ≥ 22.22, kéo theo undici 8 lỗi khi chạy trên Node 20),
  **@testing-library/jest-dom 6.9.x** (6.10+ cần Node ≥ 22). Đã kiểm chứng toàn bộ
  lint/typecheck/test/build trong container `node:20-alpine`.
- **Rủi ro:** Node 20 đã hết hạn hỗ trợ (EOL 30/04/2026). Khuyến nghị viết ADR mới để chuyển
  sang Node 22 LTS (hoặc 24) sớm; khi đó có thể nâng vitest/jsdom/jest-dom.
- Bật sẵn các future flag v7 của React Router để nâng cấp sau không đổi hành vi.
- shadcn/ui: các component (`button`, `input`, `label`, `card` trong `src/shared/ui/primitives`)
  được thêm bằng tay; `components.json` đã cấu hình để dùng CLI `shadcn add` về sau.

## Hệ quả

- Nâng các mốc này cần ADR mới và một PR riêng.
