# Hồ sơ quản trị CK08

Bản ngày 05/12/2026 để **C** rà và xác nhận. Phạm vi là demo học thuật cục bộ trên dữ liệu mô phỏng hoặc dữ liệu đã được phép sử dụng. Web hỗ trợ gợi ý việc làm, hỏi đáp có nguồn và ghi ứng tuyển mô phỏng sau xác nhận. Điều kiện đạt và tình trạng kiểm thử nằm trong [SRS](srs.md) và [checklist](teacher-checklist.md).

| Hạng mục | Kiểm soát và người phụ trách |
|---|---|
| **Dữ liệu và nguồn** | **C** xác định dữ liệu mô phỏng, nguồn công khai được phép dùng, phiên bản và phạm vi chia sẻ trong [data card](data-card.md). Giữ bản gốc khi chuẩn hóa, ghi rõ ca tổng hợp, thay đổi hạn và mã. Dữ liệu cá nhân thật và bí mật chỉ được xử lý theo quy trình sự cố nếu phát hiện nhầm vào tập. |
| **Quyền và thao tác ghi** | **A** quản lý tài khoản demo và kiểm tra quyền theo [API](api.md). Sinh viên xem hồ sơ của mình. Reviewer nhập JD/nguồn theo quyền. Admin xem số liệu và nhật ký. Backend kiểm quyền đối với từng tài nguyên. Công cụ ghi chỉ nhận xác nhận đúng người, đúng tham số, còn hạn và dùng một lần. |
| **Mô hình và giải thích** | **B** lưu phiên bản mô hình, ngưỡng và phiên bản dữ liệu. CV, JD, nguồn RAG và đầu ra mô hình được xử lý như dữ liệu. Gợi ý thiếu căn cứ cần hiển thị trạng thái phù hợp. Dùng Ollama cục bộ cho demo, để người có quyền rà kết quả sàng lọc trước khi duyệt JD. |
| **Công bằng** | **B + C** chạy UR05 trên cùng 30 CV giữ riêng của UR01 sau khi khóa ngưỡng. So sánh theo ngành và giới với mẫu số và quy mô nhóm được ghi rõ. Kiểm tra thay đổi giới tính hoặc quê quán khi thông tin chuyên môn giữ nguyên. Giữ metadata dùng để đo công bằng ngoài đầu vào xếp hạng. Nếu nhóm thiếu mẫu hoặc kết quả không ổn định, ghi rõ và chờ bổ sung bằng chứng. |
| **Giữ và xóa dữ liệu** | Khóa demo hết hạn sau 7 ngày. **C + A** cần chốt riêng thời gian lưu tệp nhập, SQLite, log, bản sao và minh chứng. Đề xuất chỉ giữ dữ liệu chi tiết trong thời gian cần cho thử nghiệm và đối chiếu, sau đó xóa các phiên demo theo lịch đã duyệt và giữ số liệu tổng hợp cần cho hồ sơ. Thời hạn xóa và người thực hiện được ghi trước khi phát hành. |
| **Hồ sơ và trách nhiệm** | **C** rà giấy phép và phiên bản dữ liệu, giả định ROI và cách công bố số đo. **D + B** đối chiếu câu hỏi, đoạn nguồn, trích dẫn và từ chối M7. A–B–C–D ghi việc dùng AI tại [khai báo](khai_bao_ai.md) và xác nhận phần mình phụ trách. |

## Xử lý sự cố

1. Khi phát hiện ghi sai quyền, lộ khóa/dữ liệu hoặc kết quả sàng lọc gây hiểu nhầm, dừng phần demo bị ảnh hưởng. **A** hạn chế quyền truy cập và lưu thời điểm, mã lần chạy, vai trò, phiên bản và trạng thái cần đối chiếu.
2. **A** xử lý khóa/quyền và kiểm tra log. **B** kiểm luồng mô hình hoặc chấm điểm. **C** xác định dữ liệu, nhãn, nguồn và phạm vi ảnh hưởng. **D** đối chiếu các ca hỏi đáp liên quan.
3. Lưu biên bản và chứng cứ tối thiểu. Che thông tin nhạy cảm khỏi tệp dùng chung. Chỉ chạy lại sau khi người phụ trách xác nhận cách xử lý và có bằng chứng thử lại ca liên quan.

**C cần chốt trước khi nộp** gồm mức rủi ro chấp nhận cho demo, người duyệt cấp quyền, lịch giữ/xóa dữ liệu, nơi lưu minh chứng và đầu mối xử lý sự cố. Xem [tiêu chí dừng](roi.md).
