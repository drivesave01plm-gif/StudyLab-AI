# Kho đề thi

Lưu các tệp `.json` theo thư mục môn học để dễ quản lý:

- `toan/`
- `cntt/`
- `vat-ly/`
- `hoa-hoc/`
- `tieng-anh/`
- `lich-su/`
- `sinh-hoc/`
- `khac/`

Không lưu mật khẩu, khóa mã hóa, API key hoặc dữ liệu tài khoản tại đây. Để một bộ đề được tải cùng kho cộng đồng, thêm metadata của đề vào `data/community-catalog.json` và đặt thuộc tính `file` trỏ tới JSON trong thư mục môn học. Tệp đề cần có `id`, `title`, `subject` và mảng `questions`; mỗi câu trắc nghiệm cần có 4 `options` cùng `answerIndex` hợp lệ.

Kho hiện không có đề mẫu được cài sẵn.
