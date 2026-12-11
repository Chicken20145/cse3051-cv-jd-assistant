# Kiến trúc CK08

Ứng dụng demo chạy trên máy nhóm. Trình duyệt gọi trực tiếp FastAPI cùng origin, SQLite giữ dữ liệu và Ollama chạy ở cổng `11434`. Dữ liệu dùng trong buổi demo là dữ liệu mô phỏng.

```mermaid
flowchart LR
    U["Web sinh viên, reviewer và admin"] --> API["FastAPI xác thực (scrypt/cookie/CSRF) và phân quyền"]
    API --> DOC["CV, tài liệu, nháp, xác nhận M8, công cụ và nhật ký"]
    DOC --> DB[("SQLite WAL")]
    API --> REC["Gợi ý Top 5"]
    DB -->|"JD đang công bố, đã duyệt, còn hạn"| REC
    REC --> EMB["Ollama BGE-M3 xếp hạng"]
    REC --> EXP["Qwen chọn & kiểm chứng đoạn trích"]
    REC -->|"Kiểm phiên bản, hạng và đoạn trích"| DB
    API --> JOB["Nháp & phiên bản JD + job_publications"]
    JOB --> M9["Cổng M9 & duyệt có lý do"]
    JOB --> DB
    API --> SUR["Khảo sát UR 04 & báo cáo SQL/CSV"]
    SUR --> DB
    API -.-> QA["Chấm cặp và hỏi đáp qua adapter"]
```

## Những luồng đã có trong nhánh A

| Luồng | Thành phần | Hành vi |
|---|---|---|
| Xác thực, phiên và bảo vệ CSRF/Origin | [app/auth.py](../app/auth.py), [app/security.py](../app/security.py), [scripts/manage_accounts.py](../scripts/manage_accounts.py) | Đăng ký công khai chỉ nhận `student`/`reviewer` (admin tạo qua CLI tương tác `getpass`, không có cờ `--password`). Mật khẩu băm bằng stdlib `scrypt` đạt chuẩn tối thiểu OWASP (`N=32768`, `r=8`, `p=3`, `maxmem=64 MiB`, salt 16 byte, so khớp hằng thời gian; vẫn xác minh hash cũ `N=16384, r=8, p=1` với `maxmem` tính động). Phiên lưu SHA-256 trong `sessions`, cookie `ck08_session` (`HttpOnly; SameSite=Lax`, hạn 8 giờ). Mọi thao tác ghi qua cookie kiểm tra `X-CSRF-Token` và `check_same_origin` (chặn `Sec-Fetch-Site: cross-site`, `Origin: null`, URL lỗi và sai `(scheme, host, effective_port)`). Giới hạn tần suất `auth_attempts`; đổi mật khẩu xoay vòng phiên và vô hiệu hóa bearer cũ. |
| Đọc, nhập và cập nhật CV/JD/tài liệu | [app/main.py](../app/main.py), [app/cv_portal.py](../app/cv_portal.py), [app/models.py](../app/models.py) | Nhận văn bản hoặc PDF có chữ (≤ 2 MiB, ≤ 30 trang). CV có chủ sở hữu và khóa lạc quan `expected_version` (`409 VERSION_CONFLICT`). Trích xuất hồ sơ ưu tiên phân tích mục xác định; fallback Ollama (`qwen2.5:3b`, ≤ 8.000 byte đã lọc PII) kiểm chứng mọi trích đoạn nguyên văn trên `cv.text` gốc (`A-06`). Tài liệu `kind="source"` chặn tài khoản `reviewer` tự đăng ký (`trusted_curator=0`). |
| Gợi ý | [app/ck08_recommendations.py](../app/ck08_recommendations.py), [ck08/recommend.py](../ck08/recommend.py) | Lấy phiên bản JD đang công bố trong `job_publications` (`status='published'`, `state='approved'`, còn hạn), dùng BGE-M3 tính cosine. Qwen chọn đoạn trích và kiểm chứng ngữ nghĩa. Backend kiểm hạng, phiên bản và đoạn trích trước khi trả; giao diện hiển thị độ tương đồng văn bản và 3 trạng thái giải thích (`grounded`, `insufficient_evidence`, `unavailable`, `A-05`). |
| Nháp, nộp, sàng lọc và công bố JD | [app/ck08_jobs.py](../app/ck08_jobs.py) | Reviewer lưu nháp (`job_drafts`), nhập PDF nháp, nộp phiên bản mới (`job_versions`, bắt đầu ở `pending_screening`, lỗi 422 giữ nguyên nháp). Kết quả M9 hợp lệ chuyển `held_for_review` hoặc `pending_approval`. Admin duyệt (`approved`), từ chối/gỡ tin (`rejected`) hoặc yêu cầu bổ sung (`needs_info`) qua cổng bắt buộc sàng lọc và lý do (`A-04`), cập nhật `job_publications` tách biệt để gỡ tin không tự phục hồi bản cũ (`A-03`). |
| Nháp đơn, cổng xác nhận M8 và ứng tuyển | [app/security.py](../app/security.py), [app/cv_portal.py](../app/cv_portal.py), [app/main.py](../app/main.py) | Cổng xác nhận 300s dùng 1 lần gắn `user_id`, `session_hash` và hash tham số + phiên bản CV/JD (`A-01`). Công cụ agent `create_application_draft` qua `/api/v1/tools/execute` bắt buộc xác nhận từ `/api/v1/application-drafts/confirmations` và chỉ lưu `status='draft'`. Nộp đơn chính thức `/api/v1/jobs/{job_id}/apply` cưỡng chế duy nhất một đơn hoạt động mỗi `(user_id, job_id)` kèm retry idempotent trả nguyên `id`/`created_at` (`A-02`). |
| Khảo sát việc làm UR 04 | [app/surveys.py](../app/surveys.py) | Admin tạo/đóng đợt khảo sát (`survey_rounds`, `survey_targets`), sinh viên thuộc đối tượng gửi phản hồi với `receipt_seq` nguyên tử (`survey_responses`). Báo cáo tính bằng SQL chọn `MAX(receipt_seq)` trước hạn (`employed`/`unemployed`), xử lý mẫu số 0 `"Chưa đủ dữ liệu"`, tách `unknown`/`non_responder`/`late_only` và xuất CSV ẩn danh. |
| Giao diện và vận hành cục bộ | `app/static/{index.html,portal.css,portal.js,reviewer.js,admin.js}`, `scripts/{manage_accounts,backup_restore,build_release}.py` | Thuần vanilla JS dùng `createElement`/`textContent` (không `innerHTML`, không `localStorage`/`sessionStorage`), khôi phục phiên qua `/api/v1/auth/session`, ẩn vùng CV với `reviewer`/`admin`. Ba script CLI có bootstrap `sys.path` chạy trực tiếp không cần `PYTHONPATH` để cấp tài khoản/di trú ID, sao lưu/phục hồi SQLite có xác minh SHA-256 + `restore_markers` và đóng gói bản phát hành cục bộ sạch. |
| Chấm cặp và hỏi đáp | [app/main.py](../app/main.py), [app/local_ai.py](../app/local_ai.py) | Có hợp đồng adapter và kiểm tra trích dẫn/dữ liệu trả về (`POST /api/v1/evaluations`, `POST /api/v1/answers`). Mặc định trả 503 khi chưa bật `--local-ai` hoặc chưa gắn adapter; commit `18e894b` trên nhánh B có phần thử nghiệm RAG M7 để tích hợp tiếp. |

Mỗi lượt gợi ý lưu hồ sơ đã chuẩn hóa, danh sách mã và phiên bản JD, điểm, trạng thái giải thích và thông tin cấu hình trả về. Khi phần giải thích thiếu căn cứ hoặc Qwen lỗi, API giữ tin và hạng. Khi BGE-M3 không dùng được, API trả trạng thái lỗi nhúng để web báo đúng tình huống.

Adapter M7 ở `18e894b` chia mỗi nguồn thành tối đa 16 đoạn, mỗi đoạn tối đa 360 ký tự. Adapter dùng ngưỡng thử `0,40`, trả trích dẫn ở mức `section="document"` và chưa trả điểm truy xuất `s` trong hợp đồng HTTP. Trước TC-26, B bổ sung chia theo cấu trúc, mã mục và phiên bản, lưu điểm truy xuất để chọn ngưỡng trên dev. D kiểm câu trả lời, nguồn và từ chối ngoài phạm vi. Xem [SRS](srs.md) và [chỉ số](metrics.md).

## SQLite và kiểm soát quyền

`app/db.py` cung cấp `SCHEMA` đầy đủ và hàm `migrate(db)` idempotent (bảo toàn `users.id` và dữ liệu cũ, khử trùng `job_applications` không phá hủy bằng cờ `superseded=1`, backfill `job_publications` không ghi đè trạng thái `withdrawn`).

| Bảng | Quan hệ và ràng buộc chính |
|---|---|
| `users` | Khóa chính, `username` duy nhất không phân biệt hoa thường, `password_hash` (scrypt), `token_hash` duy nhất, `bearer_disabled`, `trusted_curator`, vai trò hợp lệ (`student`/`reviewer`/`admin`), hạn khóa. |
| `sessions` & `auth_attempts` | `sessions` lưu `token_hash` (SHA-256), `user_id`, `csrf_token`, `expires_at`, `revoked_at`. `auth_attempts` theo dõi giới hạn tần suất theo bucket. |
| `documents` | Khóa ngoại chủ sở hữu, loại `cv/jd/source`, độ dài và phiên bản `version`. |
| `confirmations` | Hash mã làm khóa chính, `user_id`, `session_hash`, `action` (`create_application`, `apply_catalog_job`, `create_application_draft`), hash tham số và phiên bản, hạn dùng, cờ `used`, `result_json` replay. |
| `applications` & `job_applications` | `applications` phục vụ ứng tuyển tài liệu nền (`UNIQUE(user_id,cv_id,jd_id)`). `job_applications` phục vụ ứng tuyển theo danh mục `job_versions`, lưu `cv_text_snapshot`, `status`, `superseded`, `confirmation_token_hash` và chỉ mục duy nhất `idx_job_apps_active_unique` trên `(user_id, job_id) WHERE superseded=0`. |
| `application_drafts` | Bản nháp đơn của sinh viên theo `UNIQUE(user_id, job_id)`, tách biệt khỏi đơn đã nộp (`status` thuộc `draft`/`submitted`). |
| `evaluations` | Lưu người gọi, CV/JD, phiên bản của hai tài liệu khi chấm và JSON kết quả đã kiểm tra. |
| `job_drafts`, `job_versions` & `job_publications` | `job_drafts` lưu nháp tin (`UNIQUE(owner_id, job_id)`). `job_versions` khóa chính `(job_id, version)`, chủ sở hữu, hạn, trạng thái (`pending_screening`, `held_for_review`, `pending_approval`, `needs_info`, `approved`, `rejected`), dữ liệu và kết quả sàng lọc/duyệt. `job_publications` theo dõi `active_version` và trạng thái công bố tường minh (`published`/`withdrawn`). |
| `recommendation_runs` | Chủ lượt, thời điểm, JSON hồ sơ, danh mục phiên bản và kết quả. |
| `survey_rounds`, `survey_targets`, `survey_responses` | Đợt khảo sát UR 04, danh sách sinh viên mục tiêu `PRIMARY KEY(round_id, student_id)` và phản hồi có `UNIQUE(round_id, receipt_seq)`. |
| `restore_markers`, `schema_migrations`, `audit_events` | `restore_markers` ghi dấu vết phục hồi (`restored_from`, `backup_utc`, `restored_at_utc`, `verified_sha256`). `schema_migrations` ghi mốc di trú. `audit_events` ghi tác nhân, hành động, mã HTTP và thời điểm với thông tin tối thiểu. |

SQLite bật khóa ngoại (`PRAGMA foreign_keys=ON`), WAL và `busy_timeout=10000`. Cổng ghi dùng `BEGIN IMMEDIATE` kết hợp khóa duy nhất để xử lý gửi trùng và đồng thời. Danh tính lấy từ phiên cookie/khóa truy cập và DB. CV, JD, PDF, tài liệu nguồn và đầu ra mô hình được xử lý như dữ liệu đầu vào không đáng tin cậy. API chỉ chấp nhận công cụ nằm trong danh sách cho phép.

## Ranh giới dữ liệu kiểm thử

A ánh xạ Excel sang schema API trong cơ sở dữ liệu test. B dùng danh mục có phiên bản và thời điểm đánh giá cố định khi thử Top 5. C giữ nhãn, bảng đối chiếu mã và tập nghiệm thu riêng khỏi đầu vào mô hình. D giữ câu hỏi nghiệm thu M7 riêng khỏi câu hỏi dùng chỉnh ngưỡng. Các quyết định và số đo được lưu theo [data card](data-card.md), [hợp đồng API](api.md) và [checklist](teacher-checklist.md).
