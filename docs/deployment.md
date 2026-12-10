# Cài đặt, dùng và bàn giao CK08

## 1. Chạy tại máy demo

Dùng Python 3.13 và [5 lệnh trong README](../README.md) để lấy nhánh `feat/ck08-recommendation-demo`. Repo yêu cầu quyền đọc GitHub. Launcher mở FastAPI tại `127.0.0.1:8000`. Truy cập [trang demo](http://127.0.0.1:8000/) hoặc [Swagger](http://127.0.0.1:8000/docs). CORS cho localhost/127.0.0.1 cổng 8000. Nếu tách frontend sang origin khác, A cập nhật danh sách origin được phép và kiểm thử.

Lần chạy đầu tạo dữ liệu seed và tệp khóa tại `var/demo-credentials.json`. Tệp này dùng tại máy demo. SQLite chỉ giữ hash của khóa. Khóa có hạn 7 ngày, còn việc giữ và xóa dữ liệu theo [hồ sơ quản trị](ho_so_quan_tri.md). Launcher giữ tài khoản đã có. Windows kế thừa quyền truy cập của thư mục, POSIX tạo tệp khóa với quyền 0600. Dùng thư mục làm việc riêng.

Dùng tham số sau khi cần tạo phiên thử riêng trên Windows PowerShell.

```powershell
.\.venv\Scripts\python.exe -m app.run --database var/ck08-trial.sqlite3 --credentials var/ck08-trial-credentials.json
```

Thêm `--prepare-only` để chỉ seed và kiểm tra tệp khóa. Có thể đặt `--port 8001` nếu cổng 8000 đang được dùng.

## 2. Kịch bản chạy theo vai

| Vai thử | Việc thử và cách đọc kết quả |
|---|---|
| **Student** | Kết nối bằng `student_a`, đọc CV của mình, nhập CV mô phỏng, xem JD và chạy gợi ý. Thử luồng ứng tuyển mô phỏng, hủy ở màn xác nhận, rồi làm lại và xác nhận một lần. Kiểm tra danh sách ứng tuyển và phản hồi gửi lặp. |
| **Reviewer** | Dùng khóa `reviewer` để nhập JD/nguồn được phép. Khi nộp phiên bản mới qua `POST /api/v1/job-versions/{job_id}`, sử dụng payload và hạn theo [hợp đồng API](api.md). Bản hiện tại mặc định `pending_screening`. Gợi ý chỉ đọc phiên bản đã duyệt, còn hạn. Nối bộ chấm M9 và luồng duyệt là đầu việc tích hợp. |
| **Admin** | Dùng khóa `admin` để kiểm tra log và thống kê tổng hợp. Đối chiếu số bản ghi trước và sau kịch bản để làm chứng cứ kiểm thử. |

Ngắt kết nối hoặc tải lại trang để xóa khóa trong bộ nhớ của tab. Dùng ba kết quả mẫu khi chỉ cần kiểm tra giao diện. Với gợi ý chạy mô hình, chuẩn bị Ollama cục bộ ở `127.0.0.1:11434` và `bge-m3:latest`. Có `qwen3.5:9b` thì có thể tạo phần giải thích được kiểm tra theo văn bản nguồn. Khi phần giải thích thiếu căn cứ, trang vẫn hiển thị gợi ý đủ điều kiện và trạng thái bằng chứng. Ngưỡng mặc định trên bản A là **0,70**. Đưa ngưỡng đã khóa từ tập dev vào cấu hình của bản đem đi nghiệm thu.

Trên nhánh A ở `ba9437f`, `POST /api/v1/answers` và `POST /api/v1/evaluations` trả 503 theo mặc định khi đến bước gọi AI. Nhánh B ở `18e894b` có thử tích hợp adapter Ollama và RAG. Kiểm tra nhánh và các luồng thật trên máy demo trước khi ghi số đo.

## 3. Kiểm tra trước khi nộp

1. Chạy lệnh kiểm trong [README](../README.md) và thử các luồng ở trên trên máy sạch. Lưu commit, hệ điều hành, cấu hình AI, kết quả và lỗi.
2. Đối chiếu [checklist](teacher-checklist.md). Xác nhận quyền GitHub của giảng viên và đóng góp của A–B–C–D. Mỗi PR dưới 200 dòng thêm/xóa, đủ năm mục, CI xanh và có một người khác duyệt. Xác nhận bảo vệ `main` trên GitHub. Cổng PR hiện chặn thay đổi nhị phân. Giữ lịch sử test trước code trong [bằng chứng test-first](evidence/test-first.md).
3. Chốt số đo UR01/UR05, M7, M8 và M9 theo [SRS](srs.md). Đưa số thực vào [đánh giá](evaluation.md) và bổ sung [hồ sơ nhóm](team-records.md). Chuẩn bị video demo 3–5 phút có phụ đề, slide và câu hỏi bảo vệ.
4. Chia thay đổi tài liệu và phần tích hợp B thành các PR theo cổng CI. Khi bộ bàn giao được nhóm xác nhận trên `main`, cập nhật lệnh clone để lấy bản phát hành, gắn tag `v1.0` và ZIP đúng tệp cần nộp. Loại `var/`, `.venv/`, `.env`, cache, `node_modules/`, khóa, log chứa dữ liệu nhạy cảm và dữ liệu thật. Giải nén để thử chạy và kiểm nội dung gói cuối trước khi nộp.
