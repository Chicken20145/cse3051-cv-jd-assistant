# CK08 · Gợi ý việc làm và hỏi đáp JD, quy chế thực tập

Đồ án CSE3051 · TS. Nguyễn Văn Tánh · Nhóm 4 thành viên. Web dùng hồ sơ mô phỏng để gợi ý tối đa 5 vị trí, giải thích bằng đoạn trích CV–JD, thử luồng ứng tuyển nội bộ qua xác nhận một lần và quản lý khảo sát tình hình việc làm theo đợt (UR 04).

## Tiến độ ngày 10/12/2026

| Luồng | Đã có | Việc tiếp theo |
|---|---|---|
| Web, API, SQLite và quyền | Bản cổng hoàn chỉnh phần A: đăng ký/đăng nhập `username`/`password` (scrypt chuẩn OWASP, phiên cookie `HttpOnly`/`SameSite=Lax`, bảo vệ CSRF + `Origin`/`Referer`/`Sec-Fetch-Site`, giới hạn tần suất), nhập văn bản/PDF có chữ, quản lý CV theo phiên bản, nháp đơn & nháp tin, xác nhận ứng tuyển ràng buộc phiên/phiên bản (`A-01`), chống trùng theo tin gốc kèm retry idempotent (`A-02`), công bố/gỡ tin không phục hồi bản cũ (`A-03`), nhật ký, thống kê và công cụ sao lưu/phục hồi/đóng gói cục bộ | A và C ký chốt OD-10 (phân tách 5 tác nhân) và OD-11 (chu kỳ sao lưu/phục hồi); chờ rà soát vận hành trước khi di trú CSDL thật |
| Gợi ý việc làm | API dùng BGE-M3 để xếp hạng và hiển thị rõ độ tương đồng văn bản + 3 trạng thái giải thích (`grounded`, `insufficient_evidence`, `unavailable`, `A-05`). Trích xuất hồ sơ CV đối chiếu nguyên văn trên `cv.text` gốc (`A-06`). Code có luồng gọi Qwen cục bộ để lấy và kiểm chứng đoạn trích CV–JD | A và B kiểm chứng giải thích có căn cứ bằng Qwen trên web. B chạy 30 CV dev, C chấm và B khóa ngưỡng trước khi chạy 30 CV giữ riêng (`UR 01`/`UR 05`) |
| Hỏi đáp (M7) | Có hợp đồng API và adapter thử Ollama trên nhánh B (`POST /api/v1/answers`, kiểm chứng trích dẫn và từ chối khi thiếu căn cứ) | B bổ sung chia đoạn theo mục và số đo truy xuất. D hoàn thiện bộ câu hỏi giữ riêng (≥20 trả lời được + ≥10 ngoài phạm vi) để chạy TC-26 cùng B |
| Sàng lọc tin (M9) | API có trạng thái `pending_screening`, `held_for_review`, `pending_approval`, `needs_info`, `approved`, `rejected`, cổng sàng lọc bắt buộc trước khi duyệt và lý do bắt buộc cho `held_for_review`/`needs_info` (`A-04`) | B và C chốt nhãn, chi phí FN/FP (OD-05) và ngưỡng trên dev rồi đo TC-16 trên 300 tin mô phỏng giữ riêng |
| Ứng tuyển và khảo sát theo SRS | Phần A đã tách lưu nháp đơn (`application_drafts`, công cụ `create_application_draft` có cổng xác nhận M8) khỏi thao tác gửi của sinh viên (`FR-05`/`FR-07`/`FR-08`) và hoàn thiện luồng khảo sát theo đợt UR 04 (`FR-13`/`FR-14`, `TC-22`/`TC-23`, xử lý mẫu số 0 `"Chưa đủ dữ liệu"`, xuất CSV ẩn danh) | A và C ký chốt định nghĩa nghiệp vụ và múi giờ chính thức cho OD-12; C đối chiếu độc lập bảng tính tay UR 04 |

Bộ mở rộng có **200 JD và 62 CV mô phỏng**. 62 CV gồm 30 dev, 30 giữ riêng và 2 ca thiếu dữ liệu. B chạy dev ngay với bộ hiện có. Các chỉ tiêu nghiệm thu và trạng thái bằng chứng nằm trong [checklist](docs/teacher-checklist.md).

## Chạy trên máy sạch bằng 5 lệnh

Cần quyền đọc repo GitHub, Git, Python **3.13** và Internet để tải thư viện. Chạy trong Windows PowerShell tại thư mục gốc repo (sau khi `git clone` và `cd` vào repo):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.lock
.\.venv\Scripts\python.exe -m app.run --database var/portal.sqlite3 --prepare-only
.\.venv\Scripts\python.exe scripts/manage_accounts.py create-admin --database var/portal.sqlite3 --username admin
.\.venv\Scripts\python.exe -m app.run --database var/portal.sqlite3 --port 8000
```

Linux/macOS: thay `.\.venv\Scripts\python.exe` bằng `.venv/bin/python`.

Mở [trang web](http://127.0.0.1:8000/) hoặc [Swagger](http://127.0.0.1:8000/docs). Tài khoản `student` (Sinh viên) và `reviewer` (Nhà tuyển dụng) tự đăng ký trực tiếp trên giao diện; tài khoản `admin` **chỉ** tạo qua CLI tương tác `scripts/manage_accounts.py create-admin` (đọc mật khẩu qua `getpass`, không có cờ `--password`, không in bí mật). Nếu muốn khởi tạo dữ liệu mẫu tổng hợp (2 CV, 2 JD, 2 tin đã duyệt và tệp khóa thử `var/demo-credentials.json` có hạn 7 ngày), thêm cờ `--demo` cho `app.run`. Giữ các tệp trong `var/` ở thư mục cục bộ.

Web và luồng quản trị/ứng tuyển/khảo sát chạy được khi máy chưa cài Ollama. Để chạy gợi ý và hỏi đáp cục bộ, dùng Ollama ở `127.0.0.1:11434` với `bge-m3:latest` để xếp hạng và `qwen2.5:3b` (hoặc `qwen3.5:9b`) để trích xuất/giải thích. Khi phần giải thích thiếu căn cứ hoặc model sinh chưa sẵn sàng, API vẫn trả các tin đã xếp hạng kèm trạng thái bằng chứng rõ ràng. Xem [hướng dẫn cài đặt và vận hành](docs/deployment.md).

## Kiểm tra, sao lưu và đóng gói cục bộ

```powershell
.\.venv\Scripts\python.exe -m pytest -q --tb=short
.\.venv\Scripts\python.exe -m app.data_quality
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe scripts/backup_restore.py backup --source var/portal.sqlite3 --backup-dir var/backups
.\.venv\Scripts\python.exe scripts/build_release.py --repo . --output-dir var/release --version v1.0.0-rc.1
```

Phục hồi sang đường dẫn mới không ghi đè CSDL gốc (`FR-12`/`TC-21`):

```powershell
.\.venv\Scripts\python.exe scripts/backup_restore.py restore --backup var/backups/<ten-file>.sqlite3 --target var/restored.sqlite3
```

Test dùng SQLite riêng theo ca và dịch vụ giả lập ở những điểm cần kết quả AI cố định. Commit `186bd43` ghi 40 ca API trước phần triển khai. Đọc [bằng chứng kỹ thuật và kết quả đánh giá](docs/evaluation.md).

## Tìm tài liệu

| Cần xem | Tài liệu |
|---|---|
| Yêu cầu sản phẩm và ca biên | [SRS v0.3 CK08](docs/srs.md) · [Spec thực thi](spec.md) |
| Luồng dữ liệu, API và vận hành | [Kiến trúc](docs/architecture.md) · [Hợp đồng API](docs/api.md) · [Cài đặt và vận hành](docs/deployment.md) |
| Dữ liệu, cách đo và kết quả | [Data card](docs/data-card.md) · [Chỉ số](docs/metrics.md) · [Đánh giá](docs/evaluation.md) |
| Chia việc và bàn giao | [Kế hoạch nhóm](docs/team-plan.md) · [Checklist của thầy](docs/teacher-checklist.md) · [Hồ sơ nhóm](docs/team-records.md) |
| Quyền, rủi ro và quản trị | [Hồ sơ quản trị](docs/ho_so_quan_tri.md) · [ROI](docs/roi.md) |

Phân công chi tiết A–B–C–D nằm ở kế hoạch nhóm. Bản [SRS Word v0.1](docs/SRS_CSE3051_v0.1.docx) được lưu làm lịch sử. Khi thay đổi, chia PR thành các phần dưới **200 dòng thêm+xóa**, chờ CI xanh và một người duyệt. Dùng checklist để xác nhận đủ hồ sơ trước khi tạo release `v1.0`.
