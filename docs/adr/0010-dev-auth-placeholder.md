# 10. Đăng nhập giả lập ở giai đoạn khung

Ngày: 2026-11-28

## Trạng thái

Chấp nhận

## Bối cảnh

Chưa có đăng nhập thật nhưng web cần phát triển được các màn hình phụ thuộc vào user và vai trò.

## Quyết định

- Backend: `get_current_user` trả user `SYSTEM_ADMIN` giả khi `APP_ENV=development` và
  không có token, kèm log warning mỗi lần. Token có mặt thì luôn được kiểm tra thật (JWT,
  ghim thuật toán, phân biệt access/refresh).
- Frontend: `LoginPage` chỉ lưu user giả (tên + vai trò chọn từ danh sách) vào `AuthContext`,
  lưu trong `sessionStorage`, để máy dùng chung ở khoa quên phiên khi đóng trình duyệt.
- Vai trò `PARENT_GUARDIAN` không xuất hiện trên cổng bệnh viện.

## Hệ quả

- Đường tắt dev không thể bật ở staging/production (`APP_ENV` khác `development`).
- Khi làm đăng nhập thật: thay `LoginPage.onSubmit` bằng lời gọi API và truyền token vào
  `signIn(user, token)`; phần còn lại không đổi.
