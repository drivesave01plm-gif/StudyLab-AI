# StudyLab AI

Ứng dụng web luyện đề, tạo câu hỏi và theo dõi tiến độ học tập.

- Mã nguồn: [github.com/drivesave01plm-gif/StudyLab-AI](https://github.com/drivesave01plm-gif/StudyLab-AI)
- Website: [drivesave01plm-gif.github.io/StudyLab-AI](https://drivesave01plm-gif.github.io/StudyLab-AI/)

## Chạy website trên GitHub Pages

Workflow tại `.github/workflows/pages.yml` tự triển khai website khi có thay đổi trên `main` hoặc nhánh `feat/*`. Trước lần triển khai đầu tiên, vào **Settings → Pages** và chọn **GitHub Actions** làm nguồn triển khai.

GitHub Pages chỉ phục vụ tệp tĩnh. Tài khoản ở chế độ này được lưu trên trình duyệt hiện tại; mật khẩu chỉ lưu dưới dạng PBKDF2 hash. Đăng nhập Pages không đồng bộ giữa thiết bị và không tạo tệp tài khoản trên GitHub.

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

`data/exams/` được chia theo môn để lưu các tệp đề JSON. Xem [data/exams/README.md](data/exams/README.md) để biết cách sắp xếp. Các tệp trong thư mục này không được tự động quét bởi GitHub Pages; dùng chức năng nhập đề trong ứng dụng hoặc cấu hình kho GitHub hiện có. Đồng bộ GitHub mặc định dùng `data/studylab-bank.json` và `data/community-catalog.json`.

## Kiểm thử

```powershell
py -m unittest discover -s tests -v
```
