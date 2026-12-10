# CK08 · Gợi ý việc làm và hỏi đáp JD, quy chế thực tập

Đồ án CSE3051 · TS. Nguyễn Văn Tánh · Nhóm 4 thành viên. Web dùng hồ sơ mô phỏng để gợi ý tối đa 5 vị trí, giải thích bằng đoạn trích CV–JD và thử luồng ứng tuyển nội bộ qua xác nhận một lần.

## Tiến độ ngày 05/12/2026

| Luồng | Đã có | Việc tiếp theo |
|---|---|---|
| Web, API, SQLite và quyền | Bản demo, nhập văn bản/PDF có chữ, quyền xem CV, ứng tuyển mô phỏng, nhật ký và thống kê | A thử ánh xạ Excel sang JSON và kiểm tra luồng nộp phiên bản JD ở cơ sở dữ liệu test |
| Gợi ý việc làm | API dùng BGE-M3 để xếp hạng. Code có luồng gọi Qwen3.5 9B để lấy đoạn trích CV–JD | A và B kiểm chứng giải thích có căn cứ bằng Qwen trên web. B chạy 30 CV dev, C chấm và B khóa ngưỡng trước khi chạy 30 CV giữ riêng |
| Hỏi đáp (M7) | Có hợp đồng API và adapter thử Ollama trên nhánh B | B bổ sung chia đoạn theo mục và số đo truy xuất. D soạn 5 câu thử kèm nguồn để cả hai chạy pilot |
| Sàng lọc tin (M9) | API đã có trạng thái chờ sàng lọc và cổng nhận kết quả theo phiên bản | B và C chốt nhãn, chi phí hai loại sai và ngưỡng trên dev. A nối bộ chấm qua API khi hợp đồng đầu vào đã chốt |
| Ứng tuyển và khảo sát theo SRS | Bản A có ứng tuyển mô phỏng với mã xác nhận và ràng buộc chống trùng | A tách lưu nháp của agent khỏi thao tác gửi của sinh viên và bổ sung tra cứu khi gửi lại. A và C triển khai khảo sát theo đợt và báo cáo UR 04 |

Bộ mở rộng có **200 JD và 62 CV mô phỏng**. 62 CV gồm 30 dev, 30 giữ riêng và 2 ca thiếu dữ liệu. B chạy dev ngay với bộ hiện có. Các chỉ tiêu nghiệm thu và trạng thái bằng chứng nằm trong [checklist](docs/teacher-checklist.md).

## Chạy trên máy sạch bằng 5 lệnh

Cần quyền đọc repo GitHub, Git, Python **3.13** và Internet để tải mã và thư viện. Các lệnh hiện lấy nhánh demo của A, nơi đã có luồng CK08. Chạy trong Windows PowerShell.

```powershell
git clone --branch feat/ck08-recommendation-demo https://github.com/Chicken20145/cse3051-cv-jd-assistant.git
cd cse3051-cv-jd-assistant
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.lock
.\.venv\Scripts\python.exe -m app.run
```

Linux/macOS: hai lệnh cuối lần lượt dùng `.venv/bin/python -m pip install --only-binary=:all: -r requirements.lock` và `.venv/bin/python -m app.run`.

Mở [trang demo](http://127.0.0.1:8000/) hoặc [Swagger](http://127.0.0.1:8000/docs). Lần đầu, launcher tạo 2 CV và 2 JD trong kho tài liệu, thêm 2 tin đã duyệt trong danh mục CK08 và tạo 4 khóa trong `var/demo-credentials.json`. Mở tệp trên máy demo và chọn khóa `student_a`, `reviewer` hoặc `admin` tùy luồng cần thử. Khóa hết hạn sau 7 ngày. Giữ tệp này trong thư mục cục bộ.

Web và ba tình huống mẫu chạy được khi máy chưa cài Ollama. Để chạy gợi ý thật, dùng Ollama cục bộ ở `127.0.0.1:11434`, `bge-m3:latest` để xếp hạng và `qwen3.5:9b` để giải thích. Khi phần giải thích thiếu căn cứ hoặc model sinh chưa sẵn sàng, API vẫn trả các tin đã xếp hạng. Xem [hướng dẫn chạy demo](docs/deployment.md).

## Kiểm tra

```powershell
.\.venv\Scripts\python.exe -m pytest -q --tb=short
.\.venv\Scripts\python.exe -m app.data_quality
.\.venv\Scripts\python.exe -m pip check
```

Test dùng SQLite riêng theo ca và dịch vụ giả lập ở những điểm cần kết quả AI cố định. Commit `186bd43` ghi 40 ca API trước phần triển khai. Đọc [bằng chứng kỹ thuật và kết quả đánh giá](docs/evaluation.md).

## Tìm tài liệu

| Cần xem | Tài liệu |
|---|---|
| Yêu cầu sản phẩm và ca biên | [SRS v0.2 CK08](docs/srs.md) · [Spec thực thi](spec.md) |
| Luồng dữ liệu, API và demo | [Kiến trúc](docs/architecture.md) · [Hợp đồng API](docs/api.md) · [Cài đặt và vận hành](docs/deployment.md) |
| Dữ liệu, cách đo và kết quả | [Data card](docs/data-card.md) · [Chỉ số](docs/metrics.md) · [Đánh giá](docs/evaluation.md) |
| Chia việc và bàn giao | [Kế hoạch nhóm](docs/team-plan.md) · [Checklist của thầy](docs/teacher-checklist.md) · [Hồ sơ nhóm](docs/team-records.md) |
| Quyền, rủi ro và việc dùng AI | [Hồ sơ quản trị](docs/ho_so_quan_tri.md) · [ROI](docs/roi.md) · [Khai báo AI](docs/khai_bao_ai.md) |

Phân công chi tiết A–B–C–D nằm ở kế hoạch nhóm. Bản [SRS Word v0.1](docs/SRS_CSE3051_v0.1.docx) được lưu làm lịch sử. Khi thay đổi, chia PR thành các phần dưới **200 dòng thêm+xóa**, chờ CI xanh và một người duyệt. Dùng checklist để xác nhận đủ hồ sơ trước khi tạo release `v1.0`.
