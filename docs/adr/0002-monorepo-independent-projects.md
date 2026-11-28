# 2. Monorepo với các project độc lập, không dùng JS workspace

Ngày: 2026-11-28

## Trạng thái

Chấp nhận

## Bối cảnh

Spec yêu cầu monorepo gồm `apps/api`, `apps/ai`, `apps/web`, `packages/api-types`. Cần chọn
cách các phần chia sẻ code và dependency.

## Quyết định

- `apps/api` và `apps/ai` là **hai uv project độc lập**, mỗi project có `pyproject.toml` và
  `uv.lock` riêng, không có package Python dùng chung. Helper idempotency (~40 dòng) được
  **nhân bản có chủ ý** ở `epicare_ai/idempotency.py`.
- Không dùng pnpm workspace. `apps/web` tham chiếu `packages/api-types` bằng alias đường dẫn
  (`tsconfig.paths` + `vite resolve.alias`) tới `../../packages/api-types/src`.
- Hợp đồng giữa API và AI worker là tên job + schema JSON (`epicare_ai/contracts.py`),
  không phải import Python.

## Hệ quả

- Mỗi service build, deploy, nâng cấp dependency độc lập (AI worker sau này có thể cần
  PyTorch/CUDA mà API không cần).
- Phải giữ đồng bộ helper nhân bản bằng review; chấp nhận được vì nó nhỏ và ổn định.
- Khi có app mobile, có thể chuyển sang pnpm workspace; khi đó viết ADR mới.
