# 1. Ghi lại các quyết định kiến trúc

Ngày: 2026-11-28

## Trạng thái

Chấp nhận

## Bối cảnh

Chúng ta cần ghi lại các quyết định kiến trúc của EpiCare để thành viên mới, người review
và chính chúng ta sau này hiểu **vì sao** hệ thống như hiện tại, không chỉ **nó là gì**.
Đây là hệ thống y tế: nhiều lựa chọn (audit, ranh giới AI, lưu trữ dữ liệu) cần truy vết được.

## Quyết định

Dùng Architecture Decision Records theo mẫu của Michael Nygard
(<https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions>).

- Mỗi ADR là một file `docs/adr/NNNN-tieu-de.md`, đánh số tăng dần, không tái sử dụng số.
- Các mục: Trạng thái, Bối cảnh, Quyết định, Hệ quả.
- ADR đã **Chấp nhận** thì không sửa nội dung; muốn đổi thì viết ADR mới và đánh dấu
  ADR cũ là "Bị thay thế bởi NNNN".
- Mọi quyết định kiến trúc trong PR phải kèm ADR.

## Hệ quả

- Có lịch sử quyết định gọn, review được cùng code.
- Tốn thêm vài phút cho mỗi quyết định; đổi lại tránh tranh luận lặp lại.
