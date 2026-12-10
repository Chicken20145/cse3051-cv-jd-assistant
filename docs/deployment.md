# Cài đặt, dùng và bàn giao CK08

## 1. Chạy tại máy cục bộ / máy demo

Dùng Python 3.13 và [5 lệnh trong README](../README.md). Repo yêu cầu quyền đọc GitHub. Launcher mở FastAPI tại `127.0.0.1:8000`. Truy cập [trang web](http://127.0.0.1:8000/) hoặc [Swagger](http://127.0.0.1:8000/docs). CORS chỉ cho phép `http://localhost:8000` và `http://127.0.0.1:8000` (`allow_credentials=True`, header `Authorization`, `Content-Type`, `X-CSRF-Token`). Mọi yêu cầu ghi bằng phiên cookie đi qua kiểm tra chặt `Origin`/`Referer`/`Sec-Fetch-Site` và `X-CSRF-Token`. Nếu tách frontend sang origin khác, A cập nhật danh sách origin được phép và kiểm thử lại.

Mặc định, `app.run` khởi tạo CSDL sạch (`--prepare-only` chỉ khởi tạo schema + `migrate(db)` mà không nạp dữ liệu mẫu). Để tạo tài khoản quản trị đầu tiên bằng mật khẩu tương tác (đọc qua `getpass`, không có cờ `--password`, không in bí mật):

```powershell
.\.venv\Scripts\python.exe -m app.run --database var/portal.sqlite3 --prepare-only
.\.venv\Scripts\python.exe scripts/manage_accounts.py create-admin --database var/portal.sqlite3 --username admin
.\.venv\Scripts\python.exe -m app.run --database var/portal.sqlite3 --port 8000
```

Khi cần chạy với AI/M9 cục bộ, truyền thêm các cờ tùy chọn của `app.run`:

```powershell
.\.venv\Scripts\python.exe -m app.run --database var/portal.sqlite3 --port 8000 --local-ai --explain-model qwen2.5:3b --threshold 0.53 --m9-model <duong-dan-model.joblib>
```

> Lưu ý: ngưỡng mặc định trong mã nguồn là `0.70`; cờ `--threshold 0.53` chỉ là tham số minh họa demo cục bộ với `bge-m3:latest`/`qwen2.5:3b`, **không** phải ngưỡng nghiệm thu đã khóa của B+C.

Khi cần khởi tạo môi trường demo dữ liệu tổng hợp (tạo 2 CV, 2 JD, 2 tin đã duyệt và tệp khóa `var/demo-credentials.json` có hạn 7 ngày, POSIX quyền `0600`), thêm cờ `--demo`:

```powershell
.\.venv\Scripts\python.exe -m app.run --demo --database var/ck08-trial.sqlite3 --credentials var/ck08-trial-credentials.json --port 8001
```

SQLite chỉ giữ hash mật khẩu (scrypt chuẩn OWASP `N=32768, r=8, p=3`) và SHA-256 của khóa/phiên. Việc giữ và xóa dữ liệu tuân theo [hồ sơ quản trị](ho_so_quan_tri.md).

## 2. Kịch bản chạy theo vai

| Vai thử | Việc thử và cách đọc kết quả |
|---|---|
| **Student** | Tự đăng ký hoặc đăng nhập `username`/`password` (hoặc `student_a` ở chế độ `--demo`). Tải PDF/dán CV, cập nhật phiên bản CV, chạy trích xuất hồ sơ (`A-06`) và gợi ý việc làm (`A-05`). Tạo nháp đơn (`application_drafts`), chuẩn bị xác nhận (`/jobs/{id}/confirmations`), hủy ở màn xác nhận rồi làm lại và gửi một lần (`/jobs/{id}/apply`); kiểm tra chống trùng và gửi lại cùng mã xác nhận (`A-01`/`A-02`). Trả lời đợt khảo sát UR 04 khi thuộc danh sách đối tượng. |
| **Reviewer** | Tự đăng ký (`trusted_curator=0`) hoặc đăng nhập tài khoản nhà tuyển dụng. Lưu bản nháp tin (`job_drafts`), thử nhập PDF nháp, thử nộp khi thiếu trường để xác nhận lỗi 422 giữ nguyên nháp (`TC-19`), sau đó nộp phiên bản hoàn chỉnh qua `POST /api/v1/job-versions/{job_id}` (hoặc `/job-drafts/{id}/submit`). Gợi ý chỉ đọc phiên bản đang công bố (`job_publications`), đã duyệt và còn hạn. Xem danh sách ứng viên vào tin của mình kèm `cv_text_snapshot` và cập nhật trạng thái đơn. |
| **Admin** | Đăng nhập bằng tài khoản tạo qua `scripts/manage_accounts.py create-admin` (hoặc `admin` ở `--demo`). Xem KPI tổng quan (`/api/v1/admin/overview`), duyệt/từ chối/gỡ tin/`needs_info` với cổng sàng lọc M9 và lý do bắt buộc (`A-03`/`A-04`), quản lý đợt khảo sát UR 04 và xuất báo cáo JSON/CSV ẩn danh (`TC-22`/`TC-23`), đối chiếu nhật ký `/audit-events` và `/metrics`. |

Đăng xuất (`POST /api/v1/auth/logout`) thu hồi phiên cookie trong DB và xóa trạng thái tab. Với gợi ý chạy mô hình, chuẩn bị Ollama cục bộ ở `127.0.0.1:11434` và `bge-m3:latest`. Có `qwen2.5:3b` (trích xuất/giải thích) hoặc `qwen3.5:9b` thì tạo phần giải thích được kiểm tra theo văn bản nguồn. Khi phần giải thích thiếu căn cứ, trang vẫn hiển thị gợi ý đủ điều kiện và trạng thái bằng chứng. Khi không bật `--local-ai`, `POST /api/v1/answers` và `POST /api/v1/evaluations` trả 503 theo mặc định.

## 3. Di trú tài khoản cũ, sao lưu, phục hồi và đóng gói cục bộ (10/12/2026)

Ba tiện ích CLI trong `scripts/` tự nạp đường dẫn gốc repo vào `sys.path` nên chạy trực tiếp được bằng `python scripts/<ten>.py ...` mà không cần đặt `PYTHONPATH`.

### 3.1. Di trú tài khoản cũ sang `username`/`password` (chỉ chạy sau khi sao lưu & có duyệt vận hành)

1. Sao lưu CSDL trước khi di trú:
   ```powershell
   .\.venv\Scripts\python.exe scripts/backup_restore.py backup --source <source.sqlite3> --backup-dir var/backups
   ```
2. Gắn `username`/`password` tương tác cho từng `user_id` hiện có trên bản sao làm việc (giữ nguyên `users.id`, toàn bộ CV/JD/đơn sở hữu và mặc định đặt `bearer_disabled=1`; chỉ thêm `--keep-bearer` khi cần giữ khóa cũ tạm thời):
   ```powershell
   .\.venv\Scripts\python.exe scripts/manage_accounts.py provision-legacy --database <copy.sqlite3> --user-id 1 --username sv1
   ```
3. Kiểm tra toàn vẹn dữ liệu:
   ```powershell
   .\.venv\Scripts\python.exe -m app.data_quality --database <copy.sqlite3>
   ```

### 3.2. Sao lưu và phục hồi có xác minh (`FR-12 / TC-21 / OD-11`)

- **Sao lưu trực tuyến:** `python scripts/backup_restore.py backup --source var/portal.sqlite3 --backup-dir var/backups` sử dụng SQLite Online Backup API (mở nguồn `mode=ro`), ghi tệp `.sqlite3` và `.meta.json` kèm SHA-256, `PRAGMA integrity_check`, `PRAGMA foreign_key_check` và số dòng từng bảng.
- **Phục hồi không ghi đè:**
  ```powershell
  .\.venv\Scripts\python.exe scripts/backup_restore.py restore --backup var/backups/<ten-file>.sqlite3 --target var/restored.sqlite3
  ```
  Lệnh từ chối nếu `--target` đã tồn tại, xác minh lại SHA-256 với `.meta.json`, kiểm `integrity_check` và `foreign_key_check`, ghi dấu mốc vào bảng `restore_markers` và giữ nguyên trạng thái các tin `pending_approval` (không tự công bố).

### 3.3. Đóng gói bản phát hành cục bộ sạch (`PR-02`)

```powershell
.\.venv\Scripts\python.exe scripts/build_release.py --repo . --output-dir var/release --version v1.0.0-rc.1
```

Script tạo `ck08-<version>.zip`, `ck08-<version>.zip.sha256`, `release-manifest.json` và `RELEASE_NOTES.md`, tự động loại trừ hoàn toàn `var/`, `.venv/`, `.env*`, `.git/`, `.agent-handoff/`, `__pycache__/`, `.pytest_cache/`, `node_modules/`, `*.sqlite3`, `*credentials*`, `*secret*` và dữ liệu riêng tư.

## 4. Kiểm tra trước khi nộp

1. Chạy lệnh kiểm trong [README](../README.md) (`pytest`, `app.data_quality`, `pip check`, `backup_restore.py`, `build_release.py`) và thử các luồng ở trên trên máy sạch. Lưu commit, hệ điều hành, cấu hình AI, kết quả và lỗi.
2. Đối chiếu [checklist](teacher-checklist.md). Xác nhận quyền GitHub của giảng viên và đóng góp của A–B–C–D. Mỗi PR dưới 200 dòng thêm/xóa, đủ năm mục, CI xanh và có một người khác duyệt. Xác nhận bảo vệ `main` trên GitHub. Cổng PR hiện chặn thay đổi nhị phân. Giữ lịch sử test trước code trong [bằng chứng test-first](evidence/test-first.md).
3. Chốt số đo UR01/UR05, M7, M8 và M9 theo [SRS](srs.md). Đưa số thực vào [đánh giá](evaluation.md) và bổ sung [hồ sơ nhóm](team-records.md). Chuẩn bị video demo 3–5 phút có phụ đề, slide và câu hỏi bảo vệ.
4. Chia thay đổi tài liệu và phần tích hợp B thành các PR theo cổng CI. Khi bộ bàn giao được nhóm xác nhận trên `main`, cập nhật lệnh clone để lấy bản phát hành, gắn tag `v1.0` và dùng `scripts/build_release.py` tạo ZIP cuối cùng. Giải nén để thử chạy và kiểm nội dung gói cuối trước khi nộp.
