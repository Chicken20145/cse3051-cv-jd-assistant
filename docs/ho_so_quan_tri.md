# Hồ sơ Quản trị Hệ thống (Bản nháp cho C rà soát)

> **Trạng thái:** **BẢN NHÁP (`Draft`)** do điều phối kỹ thuật khởi tạo từ `docs/srs.md` và `inputs/project-brief.md`. **C** là chủ sở hữu (`PR-05`), chịu trách nhiệm rà soát, điền các quyết định mở và chốt bản chính thức. Tài liệu này không tuyên bố tuân thủ pháp lý hay chứng nhận chuẩn bên ngoài.

## 1. Phạm vi & Bối cảnh vận hành (Từ SRS)
- **Mục đích:** Trợ lý học thuật đối chiếu CV–JD theo rubric tường minh và hỏi đáp RAG có trích dẫn trên dữ liệu tổng hợp/công khai có giấy phép phù hợp.
- **Nguyên tắc an toàn mặc định:**
  - Chỉ sử dụng **dữ liệu tổng hợp**; không đưa CV thật, dữ liệu cá nhân thật hay khóa bí mật vào hệ thống/Git/log.
  - **Rà soát thủ công bắt buộc:** Mô hình chỉ gợi ý điểm/ngưỡng (`FR-10`); không tự động loại ứng viên thật hay gửi hồ sơ/email thật.
  - **Vận hành cục bộ mặc định:** Chạy demo cục bộ (FastAPI + SQLite + Ollama); tùy chọn nhà cung cấp đám mây **tắt mặc định**, lỗi cloud không được nới rộng quyền ghi (`FR-09`).
  - **Dữ liệu không đáng tin cậy:** Văn bản CV/JD, đoạn trích RAG và đầu ra công cụ không được coi là chỉ thị thực thi (`NFR-02`).

## 2. Bảng quyết định quản trị (Chờ C rà soát & chốt)

| Hạng mục (Theo M6) | Bối cảnh kỹ thuật hiện có | Trường cần C quyết định & điền |
|---|---|---|
| **Mức độ rủi ro** | Hệ thống học thuật, dữ liệu tổng hợp, có rủi ro tiêm nhiễm prompt (`NFR-02`), thiên lệch chấm điểm (`FR-02`) và suy diễn sai (`FR-04`). | **Chờ C chốt:** Phân loại mức rủi ro (Thấp/Trung bình/Cao) và ngưỡng chấp nhận trước khi demo. |
| **Lưu giữ & Xóa dữ liệu (`OD-04`)** | Tài khoản demo phần A dự kiến hết hạn sau 7 ngày (`spec.md`); chưa có quy trình xóa định kỳ toàn hệ thống. | **Chờ C & A chốt:** Thời hạn lưu giữ `HoSoCV`, `KetQuaDanhGia`, `NhatKyKiemToan` và quy trình xóa/ẩn danh hóa. |
| **Người xem & Chủ sở hữu** | Backend tách vai trò Sinh viên / Người đánh giá DN / Quản trị viên demo (`OD-10`); `NhatKyKiemToan` loại bí mật và dữ liệu thừa (`NFR-06`). | **Chờ C chốt:** Ai được xem hồ sơ nào, ai chịu trách nhiệm phê duyệt cấp quyền và kiểm tra log. |
| **Công bằng & Giải thích** | Cấm bịa thành tích hoặc suy diễn đặc điểm được bảo vệ/tính cách (`FR-03`); thiếu đề cập không suy thành thiếu kỹ năng (`FR-02`). | **Chờ C chốt:** Tiêu chí rà soát thủ công khi mẫu CV–JD có dấu hiệu thiên lệch giữa các nhóm giả lập. |
| **Bản quyền & Trách nhiệm** | Chỉ dùng dữ liệu tổng hợp hoặc nguồn có giấy phép phù hợp; ghi nhận hỗ trợ AI tại `docs/khai_bao_ai.md`. | **Chờ C chốt:** Kiểm tra giấy phép các tài liệu nguồn RAG (4–6 tài liệu) và tuyên bố trách nhiệm học thuật. |
| **Kế hoạch sự cố** | Đã thiết kế chế độ suy giảm an toàn khi Ollama tắt/cloud lỗi (`FR-09`) và chặn ghi khi chưa xác nhận (`FR-07`). | **Chờ C chốt:** Quy trình xử lý khi phát hiện ghi trái phép, rò rỉ dữ liệu hoặc lỗi mô hình trong lúc demo/bảo vệ. |
