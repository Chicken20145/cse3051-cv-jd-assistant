# Giao diện cổng Hồ sơ & Việc làm (Slice 2)

## Kiến trúc tĩnh & điều hướng
- Giao diện thuần HTML/CSS/JS không thêm framework hay CDN ngoài: `app/static/index.html`, `app/static/portal.css`, `app/static/portal.js`, phục vụ qua `/static` trong `app/main.py`.
- Bốn mục điều hướng dùng hash: `#viec-lam` (mặc định), `#ho-so`, `#hoi-dap`, `#don-ung-tuyen`.
- Giao diện sáng tối giản (nền trắng/xám lạnh `#f5f7fa`, chữ xanh đậm `#0f2338`, nút chính xanh ngọc `#0f7653`, tương phản thân chữ và placeholder `>= 4.5:1`, vùng chạm `>= 44px`, hỗ trợ `prefers-reduced-motion`, phản hồi tốt ở `1440px` và `390px` không tràn ngang).

## Luồng chính & cập nhật CV
1. **Trang chủ gọn (`#viec-lam`):** Bố cục 2 cột (1/3 bên trái: `Thông tin của bạn` tóm tắt ngắn CV đang chọn + liên kết sang `#ho-so`; 2/3 bên phải: `Việc làm phù hợp` kèm mở rộng `Xem yêu cầu` theo đúng `job_id` + `version`, và danh mục việc làm thật gập bên dưới). Không đặt form tải CV hay trình sửa dài trên trang chủ.
2. **Hồ sơ của tôi (`#ho-so`):** Nơi duy nhất để `Thêm CV` (PDF `<= 2 MiB`, `<= 30` trang hoặc dán chữ), chọn CV, xem trích đoạn nguồn trong `<details>` gập, chỉnh sửa thông tin tìm việc trong phiên (lưu theo từng `cv_id:version` trong bộ nhớ, giữ nguyên khi đổi tab, xóa khi cập nhật/thay PDF/đăng xuất), và `Cập nhật CV` (`PUT /api/v1/cvs/{id}` / `POST /api/v1/cvs/{id}/replace` với `expected_version`, `409 VERSION_CONFLICT` yêu cầu tải lại).
3. **Trích xuất CV (`POST /api/v1/profiles/from-cv`):** Nhận diện tiêu đề tiếng Việt/tiếng Anh (kể cả `SUMMARY`, `WORK EXPERIENCE`, `EDUCATION`, `TECHNICAL SKILLS`), giữ nguyên trích dẫn nguồn xác thực (kể cả dòng bọc PDF), ngân sách đầu vào đã lọc tối đa `8.000` byte UTF-8 (vượt mức báo rõ `analysis_unavailable`, không cắt ngầm), dùng model trích xuất riêng qua `CK08_CV_EXTRACT_MODEL` (mặc định `qwen2.5:3b`, không đổi model chấm điểm/RAG hay ngưỡng gợi ý `0,70`).
4. **Danh mục việc làm (`GET /api/v1/jobs`):** Lọc từ khóa/địa điểm trên trang hiện tại, phân trang theo `limit/offset`, định dạng tiền tệ/ngày bằng `Intl`, lương chưa nêu hiển thị `Chưa nêu mức lương`, tách bạch mã tin chuỗi `job_id` với `jd_id` số ở `#don-ung-tuyen`.

## An toàn, phân quyền & giới hạn
- Khóa đăng nhập chỉ lưu trong bộ nhớ JS, ô mật khẩu được xóa ngay sau khi đăng nhập; không lưu token hay nội dung CV vào `localStorage`, `sessionStorage` hay URL. Đăng xuất/đổi tài khoản xóa toàn bộ dữ liệu, bản nháp và hủy yêu cầu đang chạy (`AbortController` + bộ đếm phiên).
- Dựng DOM hoàn toàn bằng `createElement`/`textContent` (không `innerHTML`, `eval`, `javascript:`). Khu vực nhà tuyển dụng và quản trị chỉ hiện theo đúng vai trò từ `/api/v1/me`.
- Khởi chạy bình thường (không tự nạp dữ liệu mẫu, giữ nguyên DB/tài khoản hiện có): `python -m app.run --database var/portal.sqlite3 --port 8000`. Chỉ nạp dữ liệu mẫu phát triển khi chủ động bật `--demo`: `python -m app.run --demo --database var/demo.sqlite3 --credentials var/demo-credentials.json --port 8000`.
- Ngưỡng gợi ý mặc định vẫn do backend giữ (`0,70`; ứng viên `0,65` chưa khóa). `grounded` chỉ là đối chiếu trích đoạn cục bộ, không kết luận phù hợp toàn diện. Kiểm tra trình duyệt trực quan thuộc bước rà soát độc lập của Codex.
