# StudyLab AI

Ứng dụng web luyện đề, tạo câu hỏi và theo dõi tiến độ học tập.

- Mã nguồn: [github.com/drivesave01plm-gif/StudyLab-AI](https://github.com/drivesave01plm-gif/StudyLab-AI)
- Website: [drivesave01plm-gif.github.io/StudyLab-AI](https://drivesave01plm-gif.github.io/StudyLab-AI/)

## Chạy website trên GitHub Pages

Workflow tại `.github/workflows/pages.yml` tự triển khai website khi có thay đổi trên `main` hoặc nhánh `feat/*`. Trước lần triển khai đầu tiên, vào **Settings → Pages** và chọn **GitHub Actions** làm nguồn triển khai.

GitHub Pages chỉ phục vụ tệp tĩnh. Tài khoản ở chế độ này được lưu trên trình duyệt hiện tại; mật khẩu chỉ lưu dưới dạng PBKDF2 hash. Đăng nhập Pages không đồng bộ giữa thiết bị và không tạo tệp tài khoản trên GitHub.

## Nhập đề bằng AI và chia sẻ lên GitHub

Trong ứng dụng, có thể tải PDF, Word `.docx`, TXT, CSV hoặc JSON (tối đa 100 MB mỗi tệp). PDF có lớp chữ và DOCX được trích văn bản ngay trên trình duyệt. PDF scan ảnh sẽ tự OCR tiếng Việt/Anh trong trình duyệt; OCR chỉ xử lý tối đa 30 trang đầu. Chỉ phần văn bản trích xuất được gửi tới nhà cung cấp AI đang chọn để phân tích, không gửi tệp PDF gốc cho OCR. Word `.doc` cũ cần lưu lại thành `.docx`. Bấm **AI phân tích & nhập câu hỏi** để trích câu hỏi trắc nghiệm, đáp án và lời giải. Câu mới sẽ được AI chấm độ khó; câu cũ chưa chấm có thể quét bằng nút **AI chấm độ khó** trong Ngân hàng đề. Các thao tác AI cần API key và có thể tiêu tốn hạn mức của nhà cung cấp.

Ở **Đăng đề lên kho**, nút chọn tệp nhận JSON/PDF/DOCX/TXT/CSV và đưa câu hỏi vào bộ đề trước khi xuất bản. Đăng trực tiếp cần GitHub token có quyền **Contents: Read & Write** cho repository và branch đã cấu hình. Các đề đưa lên repository là công khai; không tải lên tài liệu có thông tin riêng tư.

Trong **Ngân hàng đề → Đề bản thân**, tạo đề có tên hoặc nhập tài liệu thành một đề riêng (có thể bỏ chọn để nhập câu rời). Mở đề để xem đáp án, lời giải và độ khó; người tạo có thể sửa/xóa câu, chấm độ khó từng câu hoặc toàn đề, rồi chủ động xác nhận chia sẻ lên GitHub. Metadata đề được lưu cùng bank JSON khi đồng bộ.

Chức năng đăng nhập và lưu tiến độ cloud chưa được cấu hình: GitHub Pages không cung cấp backend, do đó tài khoản và dữ liệu học tập chưa đồng bộ giữa thiết bị. Cần tạo backend/auth (chẳng hạn Supabase hoặc Firebase), cấu hình project và quyền truy cập trước khi chuyển dữ liệu người dùng lên cloud.

## Chạy máy chủ tài khoản mã hóa trên máy cá nhân

Chế độ này tạo tệp kho tài khoản mã hóa riêng ngoài dự án. Máy chủ chỉ lắng nghe `127.0.0.1`, không mở cổng ra mạng.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py server.py
```

Mở [http://127.0.0.1:8765](http://127.0.0.1:8765). Mật khẩu không được lưu dạng văn bản: máy chủ tạo PBKDF2-SHA256 hash, rồi mã hóa toàn bộ hồ sơ bằng Fernet. Tệp `accounts.enc` và khóa `vault.key` mặc định nằm trong `%USERPROFILE%\.studylab-ai\`, không nằm trong repository. Hãy sao lưu cả hai tệp ở nơi riêng tư; mất khóa sẽ không thể giải mã kho tài khoản. Không tải chúng lên GitHub.

## Thư mục đề thi

`data/exams/` được chia theo môn để lưu các tệp đề JSON. Ba bộ đề mẫu môn Toán, Vật lý và Tiếng Anh được khai báo trong `data/community-catalog.json`; mỗi mục trỏ tới tệp câu hỏi riêng trong thư mục môn tương ứng. Ứng dụng tải các đề này khi đồng bộ kho cộng đồng. Xem [data/exams/README.md](data/exams/README.md) để biết cách thêm đề.

## Kiểm thử

```powershell
py -m unittest discover -s tests -v
```
