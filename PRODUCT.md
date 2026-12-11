# Hồ sơ & Việc làm — CK08

Người dùng chính là sinh viên tìm nơi thực tập hoặc công việc đầu vào. Giao diện ưu tiên một việc: nạp CV, xem thông tin hệ thống đọc được, rồi xem các tin được gợi ý. Người dùng có thể sửa thông tin thiếu hoặc sai, sửa CV đã lưu hoặc thay PDF.

## Luồng và dữ liệu

- Trang Việc làm (`#viec-lam`): bảng tóm tắt 2 cột gọn (1/3 bên trái hiển thị thông tin chuyên môn ngắn gọn của CV đang chọn và nút chuyển sang Hồ sơ; 2/3 bên phải hiển thị Việc làm phù hợp kèm mở rộng `Xem yêu cầu` theo đúng `job_id` + `version`, và danh mục việc làm thật gập bên dưới). Không đặt form tải CV, trình sửa CV hay dữ liệu mẫu trên giao diện thường.
- Hồ sơ của tôi (`#ho-so`): nơi duy nhất để thêm CV (PDF hoặc văn bản), chọn CV, xem trích đoạn nguồn trong mục gập, điều chỉnh thông tin tìm việc trong phiên (lưu theo `cv_id:version` trong bộ nhớ, không ghi đè CV đã lưu), và cập nhật/thay PDF theo `expected_version` (xung đột 409 yêu cầu tải lại bản mới nhất).
- Hỏi đáp: hỏi về quy chế và thực tập; giữ nguyên trích dẫn, từ chối và trạng thái chưa sẵn sàng của backend.
- Đơn ứng tuyển: đối chiếu CV với tài liệu JD và thử tạo đơn qua xác nhận ghi một lần. Đây là thao tác thử trong hệ thống, không gửi hồ sơ ra doanh nghiệp.
- Danh mục tin dùng job_id chuỗi và version. Luồng đối chiếu cũ dùng jd_id số. Hai loại mã không được tự chuyển đổi cho nhau.

## Giới hạn phải nói đúng

FastAPI, SQLite và HTML/CSS/JavaScript thuần. Khóa truy cập là cơ chế đăng nhập của bản chạy cục bộ. Khóa và bản nháp chỉ giữ trong bộ nhớ; đăng xuất phải xóa dữ liệu trên giao diện và chặn phản hồi cũ xuất hiện lại.

PDF tối đa 2 MiB, 30 trang, phải có văn bản đọc được; không OCR ảnh quét. Phân tích tự động có thể cần người dùng bổ sung thông tin. Chỉ hiển thị điều có trong CV, dữ liệu tin và phản hồi API.

BGE-M3 xếp hạng và Qwen tạo lời giải thích khi dịch vụ cục bộ sẵn sàng. Không diễn giải cosine thành xác suất được tuyển. Ngưỡng mặc định vẫn do backend quyết định; ứng viên ngưỡng dev chưa tự động trở thành ngưỡng nghiệm thu. Kiểm tra giao diện với phản hồi mô phỏng không chứng minh chất lượng AI hoặc kết quả tập giữ riêng.

## Yêu cầu trải nghiệm

Tiếng Việt ngắn, tự nhiên; không đưa mã vai trò, rubric, JSON, dữ liệu mẫu hay chi tiết điều phối AI vào luồng người dùng thường. Khởi chạy mặc định (`python -m app.run`) không tự nạp dữ liệu mẫu; chỉ nạp dữ liệu mẫu phát triển khi bật `--demo`. Thông báo lỗi nêu cách xử lý; dữ liệu thiếu không được bịa thêm. Hỗ trợ bàn phím, màn hình nhỏ và trạng thái chờ/rỗng/lỗi.
