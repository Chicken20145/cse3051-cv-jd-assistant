# Cài đặt, dùng và bàn giao

Chạy 5 lệnh trong README trên Python 3.13. Server chỉ nghe 127.0.0.1. UI dùng cùng origin; CORS chỉ cho localhost/127.0.0.1 cổng 8000. Đổi port được bằng `python -m app.run --port 8001`, nhưng nếu tách frontend thì phải cập nhật allowlist và test trước.

`python -m app.run --prepare-only` chỉ seed/kiểm credentials, không mở server. Có thể chọn `--database var/demo-new.sqlite3 --credentials var/demo-new-credentials.json` cho phiên demo độc lập. Launcher không xóa hay ghi đè tài khoản sẵn có. Khóa hết hạn sau 7 ngày là hạn xác thực, **không phải chính sách xóa dữ liệu**. Credentials lưu riêng, DB chỉ có hash. Windows kế thừa ACL của thư mục người dùng; không đặt workspace trong thư mục chia sẻ công khai. POSIX tạo tệp credentials với quyền 0600.

Luồng demo: kết nối student_a → đọc CV/JD → nhập CV tổng hợp mới → chọn cặp → xem preview ứng tuyển → hủy một lần để kiểm không ghi → mở lại và xác nhận → xem danh sách ứng tuyển. Đánh giá/hỏi đáp hiện hiển thị 503 chờ B. Đổi tài khoản reviewer để nhập JD; admin để xem audit và biểu đồ số bản ghi. Ngắt kết nối xóa dữ liệu phiên trên trang; tải lại mất khóa trong bộ nhớ.

## Git và CI

Repo khởi tạo mới: các commit test xuất hiện trước mã API, không có PR khởi tạo và không được mô tả bootstrap là PR <200 dòng. Không rewrite lịch sử để giả đóng góp. Từ baseline này, mỗi thay đổi dùng nhánh riêng và PR <200 dòng thêm+xóa, đầy đủ 5 mục, CI tests xanh và một người khác duyệt. CI kiểm test, compile, dependency consistency, seed quality, kích thước PR (binary diff bị chặn để không bỏ qua số dòng).

GitHub branch protection/ruleset là cấu hình trên máy chủ, không phải chỉ thêm workflow là đủ; xem trạng thái đã xác minh trong docs/evaluation.md. A cần username B/C/GV để mời đúng người; không gửi lời mời cho tài khoản suy đoán. Người viết không tự duyệt/merge PR. B/C đóng góp từ tài khoản thật, không tạo commit giả thay người khác.

## Trước khi nộp

Đối chiếu docs/teacher-checklist.md, hoàn thành B/C và toàn bộ nghiệm thu, chạy trên máy còn lại. Cập nhật số đo thật và hồ sơ thật. Chỉ sau đó tạo tag `v1.0` trước hạn chính thức và ZIP từ các tệp Git được phép. Không ZIP toàn bộ workspace: loại var/, .venv/, .env, cache, node_modules, secrets và dữ liệu thật. Bản này chưa tạo release/tag v1.0 vì AI và đánh giá chưa hoàn thành. Video dự phòng 3–5 phút có phụ đề vẫn bắt buộc dù không chọn M10.
