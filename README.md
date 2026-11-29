# CSE3051 · Trợ lý CV–JD và hỏi đáp quy chế

Repo nhóm 3 người, dự án 3 tuần. **A**: web/FastAPI/SQLite/quyền/CI (16 GB RAM hệ thống). **B**: Ollama/AI/RAG/M9 (24 GB RAM). **C**: SRS, dữ liệu vàng, đánh giá, quản trị và hồ sơ nhóm.

Phần A đã có API và giao diện demo: nhập văn bản/PDF có chữ, đọc CV đúng chủ, JD dùng chung, công cụ đọc, ứng tuyển mô phỏng có xác nhận dùng một lần, nhật ký và thống kê. Mục **Gợi ý việc làm** dùng BGE-M3 và Qwen3.5 9B qua Ollama. Chạy với `--with-ollama` để bật thêm **Kiểm tra hồ sơ** và **Hỏi đáp**.

## Chạy trên máy sạch bằng 5 lệnh

Cần Git và Python **3.13** có sẵn, Internet để clone/cài dependency. Không cần Node, Docker, khóa cloud hoặc Ollama cho phần A. Windows PowerShell:

```powershell
git clone https://github.com/Chicken20145/cse3051-cv-jd-assistant.git
cd cse3051-cv-jd-assistant
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.lock
.\.venv\Scripts\python.exe -m app.run
```

Linux/macOS: hai lệnh cuối lần lượt dùng `.venv/bin/python -m pip install --only-binary=:all: -r requirements.lock` và `.venv/bin/python -m app.run`.

Mở **http://127.0.0.1:8000/**; Swagger ở **http://127.0.0.1:8000/docs**. Lần đầu, launcher sinh 2 CV + 2 JD tổng hợp và 4 khóa ngẫu nhiên tại `var/demo-credentials.json`. Mở tệp này **trên máy của bạn**, dùng khóa `student_a` để thử luồng CV/ứng tuyển, `reviewer` để nhập JD/nguồn, `admin` để xem audit/thống kê. Không đưa tệp credentials vào Git, ảnh nộp bài hay hội thoại. Chạy lại giữ nguyên dữ liệu và khóa; khóa demo hết hạn sau 7 ngày.

Gợi ý cần Ollama ở `127.0.0.1:11434` với `bge-m3:latest` và `qwen3.5:9b`. Khi chỉ có BGE-M3, tin vẫn được xếp hạng và trang báo nếu lý do tạm thời chưa có. Ba tình huống mẫu có thể thử khi máy chưa có Ollama. Chỉ nhập hồ sơ mô phỏng vào bản demo.

## Bật Qwen cho web trên cùng máy

Từ thư mục có `app/` trong gói đã nối AI, cài Ollama và khởi động ứng dụng Ollama. Nếu chưa có model, chạy hai lệnh `pull` một lần. Sau đó khởi động web:

```powershell
ollama pull bge-m3:latest
ollama pull qwen3.5:9b
ollama list
.\.venv\Scripts\python.exe -m app.run --with-ollama
```

Mở `http://127.0.0.1:8000/` và đăng nhập demo. Dùng kỹ năng `Python, FastAPI, SQL`, ngành `Công nghệ thông tin` và sở thích `Thực tập lập trình backend` để thử mục gợi ý. CV và JD Python mẫu thử phần kiểm tra hồ sơ. Hỏi `Vị trí thực tập Python kéo dài bao nhiêu tuần?` để thử trích dẫn.

`/health` với `ai_ready: true` cho biết đã bật bộ kết nối. Một lượt bấm thật mới xác minh model đang trả lời. Nếu thiếu model hoặc Ollama tắt, web báo chức năng chưa sẵn sàng hoặc chưa có lý do. Web và Ollama dùng cổng cục bộ trên cùng máy. Bản này dùng rubric và ngưỡng thử, chưa bật M9 trên web.

## Kiểm tra

```powershell
.\.venv\Scripts\python.exe -m pytest -q --tb=short
.\.venv\Scripts\python.exe -m app.data_quality
.\.venv\Scripts\python.exe -m pip check
```

Test dùng SQLite riêng cho từng ca; không cần mô hình và không đo chất lượng AI. Commit `186bd43` lưu 40 ca API trước mã triển khai. Bộ hiện tại bổ sung kiểm tra hợp đồng AI, phiên bản nguồn, công cụ repo và launcher; xem [bằng chứng](docs/evaluation.md).

## Tài liệu và bước làm tiếp

- [SRS Markdown](docs/srs.md), [SRS Word](docs/SRS_CSE3051_v0.1.docx), [spec và ca biên](spec.md).
- [Hợp đồng API cho A/B](docs/api.md), [kiến trúc và DB](docs/architecture.md), [cài đặt/vận hành](docs/deployment.md).
- [Đối chiếu tiêu chí thầy](docs/teacher-checklist.md), [kế hoạch 3 tuần](docs/team-plan.md).
- [Dữ liệu](docs/data-card.md), [chỉ số](docs/metrics.md), [quản trị nháp](docs/ho_so_quan_tri.md), [ROI nháp](docs/roi.md), [hồ sơ nhóm cần lập thật](docs/team-records.md), [khai báo AI](docs/khai_bao_ai.md).

Chưa có starter ZIP/trang đề tài chi tiết của thầy để đối chiếu; tên thật, mã nhóm, hạn nộp và tài khoản GitHub của B/C/GV còn thiếu. Chưa phát hành `v1.0`; không coi phần A là toàn bộ M1–M9 đã nghiệm thu. Mọi thay đổi sau khởi tạo đi qua PR **<200 dòng thêm+xóa**, CI xanh và một người duyệt; không tự merge.
