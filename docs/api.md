# Hợp đồng API CK08

Base URL demo là `http://127.0.0.1:8000/api/v1`. Schema thực thi nằm ở `/openapi.json`; thử gọi API ở `/docs`. Bảng bên dưới mô tả nhánh A đã đồng bộ SRS v0.3 tại mốc 10/12/2026 (bảo toàn toàn bộ hợp đồng nền trước đó). Các request JSON từ chối trường thừa (`extra="forbid"`). Khi demo, chỉ gửi CV mô phỏng và JD đã chuẩn bị cho mục đích kiểm thử.

## Danh tính và quyền

Hệ thống hỗ trợ hai cơ chế xác thực do backend quản lý độc lập (không nhận user/role từ request):

1. **Tài khoản `username`/`password` và phiên cookie (khuyến nghị, bổ sung 10/12/2026):** Mật khẩu băm bằng stdlib `hashlib.scrypt` đạt mức tối thiểu OWASP (`N=32768`, `r=8`, `p=3`, `maxmem=64 MiB`, salt ngẫu nhiên 16 byte, so khớp hằng thời gian; vẫn xác minh được hash cũ `N=16384, r=8, p=1`). Sau đăng ký/đăng nhập, máy chủ cấp cookie `ck08_session` (`HttpOnly`, `SameSite=Lax`, `Secure` trên HTTPS, hạn 8 giờ, chỉ lưu SHA-256 trong bảng `sessions`) cùng `csrf_token`. Mọi yêu cầu ghi (`POST`/`PUT`/`DELETE`) dùng phiên cookie bắt buộc gửi kèm header `X-CSRF-Token` và qua kiểm tra chặt `Origin`/`Referer`/`Sec-Fetch-Site` (chặn `Sec-Fetch-Site: cross-site`, `Origin: null`, URL lỗi định dạng và sai `(scheme, host, effective_port)`; chỉ chấp nhận tương đương loopback `localhost` ↔ `127.0.0.1` trên cùng `scheme` và `port`). Đăng ký/đăng nhập có giới hạn tần suất (`429 RATE_LIMITED`, 10 lần/300 giây trong `auth_attempts`).
2. **Bearer token (tương thích ngược cho tài khoản demo/API cũ):** Header `Authorization: Bearer <khóa ngẫu nhiên do seed tạo>`. DB chỉ lưu SHA-256 khóa; khóa hết hạn sau 7 ngày; bị vô hiệu hóa ngay (`bearer_disabled=1`) khi tài khoản chuyển sang mật khẩu qua `scripts/manage_accounts.py provision-legacy` hoặc `POST /api/v1/auth/change-password`. UI không lưu khóa hay phiên trong `localStorage`/`sessionStorage`.

| Vai trò | Quyền |
|---|---|
| `student` | Tự đăng ký công khai; tạo/đọc/cập nhật CV của mình; xem JD/nguồn; đánh giá cặp của mình; tạo nháp đơn, chuẩn bị xác nhận và ứng tuyển mô phỏng; trả lời khảo sát UR 04 khi thuộc đối tượng |
| `reviewer` | Tự đăng ký công khai (`trusted_curator=0`); tạo nháp và nộp phiên bản JD của mình; xem và cập nhật trạng thái đơn ứng tuyển vào tin mình sở hữu (kèm `cv_text_snapshot`); không xem CV tùy ý. Chỉ tài khoản `reviewer` có `trusted_curator=1` hoặc `admin` mới xuất bản được tài liệu quy chế nguồn (`kind="source"`) |
| `admin` | **Không** cho phép tự đăng ký công khai (chỉ tạo qua CLI nội bộ `scripts/manage_accounts.py create-admin`); duyệt/từ chối/gỡ tin/`needs_info` sau sàng lọc M9; quản lý đợt khảo sát UR 04 và xem báo cáo tổng hợp; xem tổng quan, audit và số đếm tổng hợp; không tự động có quyền xem CV riêng tư (`GET /api/v1/job-applications` bỏ trường `cv_text_snapshot`) |

Phân công A–B–C–D được ghi ở [kế hoạch nhóm](team-plan.md). Bảng trên mô tả quyền của tài khoản sản phẩm (đối chiếu OD-10 vẫn theo dõi mở cùng C).

## Xác thực tài khoản và phiên (10/12/2026)

| Method / đường dẫn | Input | Kết quả / mã thành công |
|---|---|---|
| POST `/auth/register` | `username`, `password` (≥8 ký tự), `role` (`student` \| `reviewer`; từ chối `admin` bằng `422`) | 201: `user`, `csrf_token`, `expires_at` + Set-Cookie `ck08_session`; trùng tên trả `409 USERNAME_TAKEN`; quá tần suất trả `429 RATE_LIMITED` |
| POST `/auth/login` | `username`, `password` | 200: `user`, `csrf_token`, `expires_at` + Set-Cookie `ck08_session`; sai thông tin trả `401 INVALID_CREDENTIALS`; quá tần suất trả `429` |
| GET `/auth/session` | Cookie hoặc Bearer | 200: `authenticated, user, csrf_token, expires_at` (khôi phục trạng thái giao diện sau F5) |
| POST `/auth/logout` | Cookie + `X-CSRF-Token` (hoặc Bearer) | 200: `{ok: true}`, thu hồi phiên trong DB (`revoked_at`) và xóa cookie |
| POST `/auth/change-password` | `current_password, new_password, confirm_password` | 200: đổi mật khẩu, đặt `bearer_disabled=1`, thu hồi toàn bộ phiên cũ và cấp phiên xoay vòng mới |

## Endpoint nền tảng

| Method / đường dẫn | Input | Kết quả / mã thành công |
|---|---|---|
| GET `/health` (ngoài base) | Không xác thực | 200: trạng thái API và adapter AI đã gắn hay chưa |
| GET `/me` | Cookie hoặc Bearer | 200: `id, role, username` |
| POST `/documents` | `kind,title,text` | 201: tài liệu và chủ sở hữu lấy từ phiên/khóa |
| POST `/documents/import` | Multipart: `kind,title,file` | 201: văn bản PDF đã trích xuất |
| GET `/documents` | `kind?`, `limit=20` (1..100), `offset=0` | 200: `items,total,limit,offset` |
| GET `/documents/{id}` | ID | 200; CV khác chủ trả 403 |
| POST `/confirmations` | `cv_id,jd_id` | 201: mã xác nhận gắn `user_id` + `session_hash`, hành động `create_application`, tham số chuẩn, thời điểm hết hạn 300s; chưa tạo ứng tuyển |
| POST `/applications` | `cv_id,jd_id,confirmation_token` | 201: bản ghi mô phỏng; trùng/gửi lại trả 409 |
| GET `/applications` | phân trang | 200: bản ghi của sinh viên hoặc vào JD của reviewer |
| POST `/tools/execute` | `name,arguments` | 200: công cụ đọc (`get_cv`, `get_jd`) hoặc công cụ ghi có xác nhận (`create_application_draft` cần mã từ `/application-drafts/confirmations`; `create_application` cần mã từ `/confirmations`). Thiếu xác nhận trả `409 CONFIRMATION_REQUIRED`, sai/hết hạn/đổi tham số trả `409 INVALID_CONFIRMATION` |
| POST `/evaluations` | `cv_id,jd_id` | 201 khi B gắn adapter hợp lệ; mặc định 503 |
| GET `/evaluations/{id}` | ID, đúng chủ | 200: kết quả cùng phiên bản CV/JD lúc chấm |
| POST `/answers` | `question` (1..2.000 ký tự) | 200 khi adapter hợp lệ; mặc định 503 |
| GET `/audit-events` | admin, phân trang | 200: tác nhân, route/tool, HTTP status và thời gian |
| GET `/metrics` | admin | 200: `cv_count,jd_count,application_count,unit=records` |
| GET `/admin/overview` | admin | 200: `users_by_role, jobs_by_state, applications_by_status, cv_count, jd_doc_count, source_doc_count, total_applications, audit_count, survey_rounds` |
| GET `/demo/recommendations/{scenario}` | Đã đăng nhập, `scenario` thuộc `grounded\|no-match\|insufficient-evidence` | 200: kết quả gợi ý mẫu tổng hợp (chỉ đọc, chưa gọi mô hình) |

`kind` thuộc `cv,jd,source`. Văn bản 1..20.000 ký tự, title 1..200 sau trim; CRLF chuẩn hóa thành LF. PDF tối đa 2 MiB, 30 trang, không mã hóa; sai loại 415, rỗng/hỏng/scan 422, quá dung lượng 413. Không lưu tệp gốc hoặc dùng tên tệp làm đường dẫn. Mã HTTP chung: 401 thiếu/sai/hết hạn xác thực; 403 sai quyền hoặc lỗi CSRF/Origin; 404 không tồn tại; 409 xác nhận/trùng/trạng thái; 422 input sai; 429 quá tần suất; 502 output AI sai; 503 AI chưa sẵn sàng/cloud bị tắt.

Endpoint `/demo/recommendations/{scenario}` chỉ đọc 3 ca mẫu tĩnh (`grounded`, `no-match`, `insufficient-evidence`), không nhận đường dẫn tệp hay URL ngoài và không đưa dữ liệu mẫu vào các endpoint thật. Ca hợp lệ thiếu xác thực trả `401`; ca ngoài danh sách (ví dụ `unknown`) trả `422 VALIDATION_ERROR`. Ca `insufficient-evidence` giữ nguyên hạng/điểm và `reason: null`, `evidence: null`.

```json
{"error":{"code":"CONFIRMATION_REQUIRED","message":"Hãy xem và xác nhận đúng cặp CV–JD trước khi ghi."}}
```

## Gợi ý việc làm và phiên bản tin CK08

| Method / đường dẫn | Đầu vào | Kết quả |
|---|---|---|
| POST `/recommendations` | Sinh viên. `skills`, `experience`, `major`, `interest`; tối đa 600 ký tự và 2.000 byte UTF-8 mỗi trường. Có thể kèm `education`, `work_experience` theo schema trong `/docs`. | 200 kèm trạng thái, tối đa 5 tin và mã lượt nếu đã lưu. |
| GET `/recommendations/{id}` | Sinh viên, mã lượt của mình. | 200 trả kết quả lưu lúc chạy. Mã không thuộc người gọi trả 404. |
| GET `/jobs` | Đã đăng nhập. `limit=20` (1..100), `offset=0`, lọc `q`, `location` (chuẩn hóa thành phố), `job_type`. | 200 `{items,total,limit,offset}` chỉ gồm phiên bản đang công bố trong `job_publications` (`status='published'`), `state='approved'` và còn hạn (`job_id` chuỗi, `version`), tách biệt với `documents.id`. |
| POST `/profiles/from-cv` | Sinh viên. `{cv_id}` (CV thuộc người gọi). | 200 `{cv_id,cv_version,status,profile,evidence,missing,method}` (`ready\|needs_information\|analysis_unavailable`; `sections\|ollama`), chỉ đọc. `sections` tách đoạn liên tiếp theo tiêu đề Anh/Việt có/không dấu `:` tới tiêu đề kế tiếp hoặc ranh giới mục cá nhân/liên hệ; fallback `ollama` (`CK08_CV_EXTRACT_MODEL`, mặc định `qwen2.5:3b`) chỉ nhận phần đã loại PII khi ≤ 8.000 byte UTF-8 và kiểm chứng trích đoạn nguyên văn trên **cả `eligible_text` lẫn `cv.text` gốc (`A-06`)**. Mục vượt 600 ký tự/2.000 byte hoặc thiếu nhóm trả `needs_information`; CV quá dài cần Ollama hoặc model lỗi trả `analysis_unavailable` và giữ phần trích hợp lệ. |
| PUT `/cvs/{cv_id}` | Sinh viên, chủ CV. `{title,text,expected_version}`. | 200 `DocumentOut` tăng `version` thêm 1; phiên bản cũ trả `409 VERSION_CONFLICT`, không ghi đè. |
| POST `/cvs/{cv_id}/replace` | Sinh viên, chủ CV. Multipart `title,expected_version,file` (PDF ≤ 2 MiB, ≤ 30 trang, có lớp chữ, ≤ 20.000 ký tự). | 200 `DocumentOut` tăng `version` thêm 1; sai PDF trả 413/415/422, sai phiên bản trả `409 VERSION_CONFLICT`. |
| POST `/job-versions/{job_id}` | Reviewer. Nội dung JD, giờ hết hạn ISO 8601 có múi giờ, `salary`, `allowance`, `experience`, `fee`. | 201 tạo một phiên bản. Mã phiên bản và trạng thái do máy chủ sinh (`pending_screening`, `held_for_review` hoặc `pending_approval`). |

Ví dụ hồ sơ đủ đầu vào là `{"skills":"Python, SQL","major":"Công nghệ thông tin"}`. Hồ sơ cần ít nhất một trường ở mỗi nhóm `skills/experience` và `major/interest`. API lấy danh mục, ngưỡng và thời điểm so sánh từ máy chủ. BGE-M3 xếp hạng, Qwen cục bộ chọn đoạn trích để giải thích. Ngưỡng mặc định **0,70** trong code hiện hành (cờ `--threshold 0.53` chỉ dùng minh họa demo cục bộ). Ngưỡng **0,63** dùng ở lượt dev cũ để so sánh và **0,65** là ứng viên bảng dev 08/12 chưa khóa. B và C sẽ chốt ngưỡng từ 30 CV dev rồi mới tích hợp cấu hình cho nghiệm thu.

| Trạng thái | Khi nào trả về |
|---|---|
| `profile_incomplete` | Thiếu ít nhất một nhóm trường. `missing` liệt kê nhóm còn thiếu. |
| `no_eligible_jobs` | Danh mục chưa có phiên bản JD đã duyệt, đang công bố và còn hạn. |
| `no_match` | Có danh mục hợp lệ và mọi tin đều dưới ngưỡng. |
| `embedding_unavailable` | Dịch vụ nhúng không sẵn sàng. |
| `ok` | Có tối đa 5 tin. Mỗi tin có hạng, cosine, mã, phiên bản và trạng thái giải thích. |

Trạng thái giải thích gồm `grounded`, `insufficient_evidence` và `unavailable`. Hai trạng thái cuối giữ điểm, hạng và để `reason/evidence` là `null`. Giao diện hiển thị rõ đây là độ tương đồng văn bản, không gọi là xác suất trúng tuyển (`A-05`). Metadata `education` gồm `status` (`student` hoặc `recent_graduate`), `year` và `is_final_year`. Cả ba khóa phải hiện diện khi gửi `education`; hai khóa sau được phép `null` và bắt buộc là `null` với `recent_graduate`. API giữ các khóa này khi chuyển sang B. `work_experience` gồm `operator` (`eq`, `gt`, `lt`) và `months`. Hai nhóm metadata được lưu cùng lượt. Đầu vào nhúng hiện dùng bốn trường văn bản chuyên môn. Giữ giới tính mô phỏng và quê quán ở dữ liệu đánh giá công bằng, bên ngoài request gợi ý.

Từ cập nhật 09/12, phần giải thích dùng thêm bước kiểm ngữ nghĩa của B sau khi tìm thấy hai đoạn nguyên văn. Chỉ trả `grounded` khi checker trả boolean `supported=true` đúng schema. Checker từ chối thì trả `insufficient_evidence`; lỗi dịch vụ hoặc sai schema thì trả `unavailable`, giữ điểm và hạng. Đây là kiểm chứng lý do cục bộ, không phải kết luận CV đáp ứng toàn bộ JD. Ngưỡng 0,65 trong gói dev 08/12 chưa khóa và chưa thay mặc định 0,70 của API.

Phiên bản mới bắt đầu ở `pending_screening`. Khi đã cấu hình hàm M9 và ngưỡng, backend chỉ nhận kết quả hợp lệ cho đúng mã và phiên bản. Điểm từ ngưỡng trở lên chuyển `held_for_review`, thấp hơn chuyển `pending_approval`. Chưa cấu hình hoặc kết quả lỗi thì giữ `pending_screening`. Bản đã công khai còn hạn vẫn được gợi ý khi bản mới chờ xử lý hoặc bị từ chối. Khi quản trị viên duyệt phiên bản mới, `job_publications` trỏ sang phiên bản mới; khi gỡ (`rejected`) phiên bản đang công khai, `job_publications` chuyển `status='withdrawn', active_version=NULL` và **không** tự phục hồi phiên bản cũ (`A-03`).

### Chuyển bảng JD sang JSON để nhập thử

A nhập từ sheet `Tin_tuyen_dung`. Giữ mã phiên bản do backend sinh, hạn theo ISO 8601 có múi giờ và ghi riêng nguồn gốc trường bị mô phỏng. Sheet nhãn và nhật ký mã phục vụ đánh giá. Các cột này nằm ngoài phần JSON gửi sang bộ chấm. Xem [data card](data-card.md) để đối chiếu mã cũ và mã mới.

| Excel | JSON và quy tắc |
|---|---|
| Tên vị trí, doanh nghiệp, loại vị trí, mô tả, yêu cầu | `title, employer, job_type, description, requirements`. Mô tả và yêu cầu tối đa 600 ký tự mỗi trường. `requirements` có thêm giới hạn 2.000 byte UTF-8. |
| Địa điểm, thời lượng làm việc, hạn, kênh nộp | `location, work_mode, expires_at, apply_channel`. Cần ít nhất một trong `location` và `work_mode`. Giữ nguyên độ chính xác của ngày nguồn; mốc giờ của fixture cần có quy ước ghi trong data card. |
| Lương, phụ cấp | `salary`, `allowance` theo `Pay`. Trạng thái `specified` cần một hoặc cả hai đầu mút là số nguyên không âm. Quy đổi “2,5 triệu đồng/tháng” thành `2500000`, `currency="VND"`, `period="tháng"`. Với `negotiable` hoặc `not_stated`, bỏ trống đầu mút hoặc gửi `null`. |
| Yêu cầu kinh nghiệm | `experience.status` là `not_required`, `preferred`, `required` hoặc `not_stated`. Điền `min_months` bằng số nguyên không âm khi có mốc tháng và được mô tả là ưu tiên hoặc bắt buộc. Với `not_required` và `not_stated`, bỏ `min_months` hoặc gửi `null`. |
| Khai báo phí và chi tiết | `fee.status` là `yes`, `no` hoặc `unknown`. Trạng thái `yes` cần `note`. Cần phân biệt học phí tự chọn và khoản bắt buộc trong tuyển dụng. |

Nhập thử một JD mô phỏng ở `POST /job-versions/JD-TEST-01` bằng tài khoản reviewer:

```json
{
  "title": "Thực tập sinh phân tích dữ liệu",
  "employer": "Doanh nghiệp mô phỏng",
  "job_type": "Thực tập",
  "description": "Hỗ trợ làm sạch dữ liệu và lập báo cáo.",
  "requirements": "Biết Excel hoặc SQL.",
  "location": "Hà Nội",
  "expires_at": "2027-01-20T23:59:59+07:00",
  "apply_channel": "Nội bộ demo",
  "fee": {"status": "unknown"},
  "salary": {"status": "not_stated"},
  "allowance": {"status": "not_stated"},
  "experience": {"status": "not_required"}
}
```

Chọn hạn còn hiệu lực theo đồng hồ môi trường test. Khi không cấu hình `--m9-model`, phản hồi dự kiến của request hợp lệ là `201`, `state=pending_screening`, `published=false`. Để B đo offline, dùng danh mục fixture đã khóa trạng thái, mốc ngày, phiên bản và hash đầu vào. Lượt chạy trên web phải đi qua danh mục được duyệt của backend.

## Luồng ghi bắt buộc (M8, A-01, A-02)

1. **Ứng tuyển theo danh mục CK08 (`apply_catalog_job`):**
   - Sinh viên gọi `POST /api/v1/jobs/{job_id}/confirmations` với `{cv_id, job_version}`. Backend trả `confirmation_token` (TTL 300s) gắn `user_id`, `session_hash`, `job_id`, `job_version`, `cv_id`, `cv_version` và thông tin bên nhận.
   - Người dùng xem và xác nhận; gửi tới `POST /api/v1/jobs/{job_id}/apply` kèm `confirmation_token`.
   - Trong `BEGIN IMMEDIATE`, backend kiểm tra phiên, TTL, hash tham số + phiên bản CV/JD (`A-01`) và chỉ mục duy nhất `idx_job_apps_active_unique` theo `(user_id, job_id)` (`A-02`). Gửi trùng với mã xác nhận mới trả `409 DUPLICATE_APPLICATION`; gửi lại cùng `confirmation_token` đã thành công trả `200` kèm `replayed: true` và nguyên `id`/`created_at` ban đầu.
2. **Công cụ agent tạo bản nháp đơn (`create_application_draft` — M8):**
   - Hai công cụ đọc: `{"name":"get_cv","arguments":{"document_id":1}}` và `get_jd`.
   - Công cụ ghi nháp `create_application_draft` qua `POST /api/v1/tools/execute` **bắt buộc** có mã xác nhận 300s dùng 1 lần cấp bởi `POST /api/v1/application-drafts/confirmations`, ràng buộc `(user_id, session_hash, action='create_application_draft', job_id, job_version, cv_id, cv_version, note)`. Thiếu mã trả `409 CONFIRMATION_REQUIRED` (0 dòng DB); sai/hết hạn/đã dùng/khác phiên/đổi phiên bản CV hoặc tham số trả `409 INVALID_CONFIRMATION` (0 dòng DB). Công cụ chỉ lưu `application_drafts` với `status='draft'`, **không** tự nộp đơn.
   - Thao tác lưu nháp trực tiếp của sinh viên trên UI (`POST /api/v1/application-drafts`) vẫn giữ riêng biệt.
3. **Ứng tuyển tài liệu nền (`create_application`):**
   - Dùng `POST /api/v1/confirmations` → `POST /api/v1/applications` (hoặc công cụ `create_application`). 10 yêu cầu đồng thời trên cùng mã xác nhận: `1×201` và `9×409`, tối đa một dòng DB.
4. Không có công cụ SQL, shell, gửi email, cấp quyền hoặc tạo xác nhận cho agent.

## Cổng tuyển dụng, bản nháp và duyệt tin (10/12/2026)

| Endpoint | Vai trò | Mô tả ngắn |
|---|---|---|
| `GET /api/v1/public/jobs` | Công khai (chỉ đọc) | Trả danh mục tin đang công bố (`job_publications.status='published'`, `state='approved'`, còn hạn); hỗ trợ lọc server-side `q`, `location`, `job_type` và phân trang `limit`/`offset`. |
| `GET /api/v1/jobs` | Đã đăng nhập | Cùng bộ lọc server-side `q`, `location`, `job_type` và phân trang cho phiên đã đăng nhập. |
| `POST /api/v1/jobs/{job_id}/confirmations` | `student` | Cấp mã xác nhận 300s dùng 1 lần gắn phiên và phiên bản CV/JD (`A-01`). |
| `POST /api/v1/jobs/{job_id}/apply` | `student` | Nộp đơn kèm `confirmation_token`, lưu bản chụp `cv_text_snapshot`; retry cùng mã trả `200` (`replayed: true`); gửi mới trùng tin gốc trả `409 DUPLICATE_APPLICATION` (`A-02`). |
| `POST /api/v1/application-drafts/confirmations` | `student` | Cấp mã xác nhận M8 (300s, dùng 1 lần, gắn phiên & `cv_version`) cho công cụ agent `create_application_draft`. |
| `POST /api/v1/application-drafts`, `GET /api/v1/application-drafts`, `DELETE /api/v1/application-drafts/{id}` | `student` | Tạo/cập nhật, liệt kê và xóa bản nháp đơn thuộc sở hữu sinh viên (`FR-05`). |
| `GET /api/v1/job-applications` | Đã đăng nhập | Lọc tùy chọn `status`, `job_id`. Sinh viên xem đơn của mình; nhà tuyển dụng xem đơn thuộc tin mình đăng kèm `cv_text_snapshot`; admin xem danh sách quản trị **không** kèm `cv_text_snapshot` (OD-10). |
| `PUT /api/v1/job-applications/{id}/status` | `reviewer` (chủ tin) / `admin` | Cập nhật trạng thái đơn: `submitted`, `reviewing`, `shortlisted`, `rejected`. |
| `POST /api/v1/job-drafts`, `GET /api/v1/job-drafts`, `DELETE /api/v1/job-drafts/{id}` | `reviewer` / `admin` | Lưu, xem và xóa bản nháp tin tuyển dụng chưa cần đủ toàn bộ trường bắt buộc (`FR-11`). |
| `POST /api/v1/job-drafts/{id}/submit` | `reviewer` / `admin` | Kiểm tra hợp lệ `JobInput` và nộp thành phiên bản tin; nếu thiếu trường/lương sai trả `422` và **giữ nguyên bản nháp** (`TC-19`). |
| `POST /api/v1/job-drafts/import-pdf` | `reviewer` / `admin` | Trích văn bản từ PDF có lớp chữ (≤ 2 MiB, ≤ 30 trang) để điền nháp tin. |
| `GET /api/v1/job-versions` | `reviewer` / `admin` | Danh sách phiên bản tin đã nộp cùng trạng thái, điểm sàng lọc M9 và lọc `state`, `q` (`reviewer` chỉ thấy tin của mình). |
| `POST /api/v1/job-versions/{job_id}/{version}/decision` | `admin` | Duyệt đăng (`approved`), từ chối/gỡ tin (`rejected`) hoặc yêu cầu bổ sung (`needs_info`). Cổng `A-04`: chặn `409 SCREENING_REQUIRED` khi còn `pending_screening`, chặn `409 REASON_REQUIRED` nếu duyệt `held_for_review` hoặc đặt `needs_info` mà thiếu `reason`, chặn `409 INVALID_STATE_TRANSITION` khi chuyển trạng thái không hợp lệ. Cổng `A-03`: cập nhật `job_publications` mà không tự phục hồi bản cũ khi gỡ tin. |

## Khảo sát việc làm theo đợt UR 04 (10/12/2026)

| Endpoint | Vai trò | Mô tả ngắn |
|---|---|---|
| `POST /api/v1/survey-rounds` | `admin` | Tạo đợt khảo sát (`code`, `title`, `cohort`, `snapshot_date`, `deadline_at`, `timezone`, `student_ids` kiểm tra đúng vai `student`); trả `201`, trùng `code` trả `409 DUPLICATE_CODE`. |
| `POST /api/v1/survey-rounds/{id}/close` | `admin` | Đóng đợt khảo sát (`status='closed'`). |
| `GET /api/v1/survey-rounds` | `admin` / `student` | Admin xem toàn bộ đợt; sinh viên chỉ thấy các đợt có mình trong `survey_targets` kèm `my_latest_response`. |
| `POST /api/v1/survey-rounds/{id}/responses` | `student` (trong đối tượng) | Ghi phản hồi (`employed` \| `unemployed` \| `unknown`, `note`) với `receipt_seq` tăng dần nguyên tử trong đợt; ngoài đối tượng trả `403`, đợt đóng trả `409 ROUND_CLOSED`. |
| `GET /api/v1/survey-rounds/{id}/report` | `admin` | Tính báo cáo chuẩn TC-22/TC-23 (chọn `MAX(receipt_seq)` có `received_at <= deadline_at` và `employed`/`unemployed`, không cho `unknown`/muộn ghi đè; mẫu số 0 trả `"Chưa đủ dữ liệu"`; báo riêng `unknown_count`, `non_responder_count`, `late_only_count`; metadata biểu đồ `y_origin=0`, `unit="%"`). |
| `GET /api/v1/survey-rounds/{id}/report.csv` | `admin` | Xuất CSV tổng hợp ẩn danh (`text/csv; charset=utf-8`), không chứa dữ liệu cá nhân từng sinh viên. |

### Trạng thái đối chiếu với SRS v0.3

| Phạm vi | Trạng thái Phần A (10/12/2026) và phần còn mở |
|---|---|
| UR 02 · tin theo phiên bản | Phần A đã hoàn thiện lưu nháp tin (`job_drafts`), cổng sàng lọc M9 + lý do duyệt (`A-04`), công bố/gỡ tin không phục hồi bản cũ (`A-03`), và sao lưu/phục hồi ghi `restore_markers` (`TC-19`–`TC-21`). Đo giữ riêng M9 300 tin chờ B/C; chu kỳ OD-11 chờ chốt. |
| UR 03 · ứng tuyển | Phần A đã tách nháp đơn (`application_drafts` + công cụ `create_application_draft` có cổng xác nhận M8) khỏi nộp đơn chính thức (`apply_catalog_job` gắn phiên/phiên bản `A-01`), ràng buộc một đơn/tin gốc và retry trả lại `id`/`created_at` gốc (`A-02`, `TC-07`, `TC-10`–`TC-12`). Chạy M8 trên model thật chờ B. |
| UR 04 · khảo sát việc làm | Phần A đã hoàn thiện API, SQL chọn `MAX(receipt_seq)` trước hạn, mẫu số 0 `"Chưa đủ dữ liệu"` và xuất CSV ẩn danh (`TC-22`–`TC-23`). Chờ C đối chiếu độc lập và ký chốt OD-12. |

## Hợp đồng gắn dịch vụ AI của B

Factory `create_app(database_path, ai=service)` nhận đối tượng Python có hai phương thức đồng bộ:

- `evaluate(cv: dict, jd: dict) -> dict`: trả đúng `EvaluationResult` trong `app/models.py`: score 0..100, criteria có criterion/label/cv_evidence/explanation, suggestions, model_id, rubric_version, mode. Nhãn `met|partial|insufficient_evidence`; bằng chứng của met/partial phải trích nguyên văn từ CV. Backend lưu ID và phiên bản CV/JD tại thời điểm chấm. Thang 0..100 thuộc kết quả chấm cặp, còn `similarity` của gợi ý là cosine.
- `answer(question: str, sources: list[dict]) -> dict`: trả `AnswerOut`. Nguồn chỉ gồm tối đa 10 JD/source được phép, không bao gồm CV. Citation gồm document_id/version/section/quote; bản A chỉ nhận `section="document"` và kiểm quote có thật trong tài liệu đúng phiên bản. `abstained=true` phải có citations rỗng; trả lời phải có citations. Trường tùy chọn `token_usage` gồm `prompt_tokens`, `completion_tokens`, `total_tokens` (số nguyên `>= 0`) và `source` thuộc `ollama | estimated | none` (`none` với tổng `0` khi chưa gọi LLM; `estimated` khi có lệnh thiếu metadata token; `ollama` khi mọi lệnh chat có metadata số nguyên thật). **Đây chưa phải RAG phân mảnh cấu trúc M7**; B bổ sung registry section/chunk ổn định và kiểm chứng mục trước khi mở rộng hợp đồng.

B phải đặt timeout hữu hạn, prompt đủ 4 phần và nhiệt độ có lý do; không tự gọi công cụ ghi trong adapter. Timeout/ConnectionError thành 503, schema/JSON lỗi thành 502, không lưu kết quả lỗi. `mode=cloud` hiện bị từ chối; không đọc/gửi khóa OpenRouter. JSON đúng và quote đúng chỉ là kiểm định dạng/nguồn, chưa chứng minh câu trả lời đúng hoặc fairness. Test provider giả chỉ dùng để kiểm hợp đồng, không đóng vai mô hình thật.

Tham khảo chính thức khi triển khai: [FastAPI security](https://fastapi.tiangolo.com/tutorial/security/first-steps/), [testing](https://fastapi.tiangolo.com/tutorial/testing/), [CORS](https://fastapi.tiangolo.com/tutorial/cors/), [SQLite transactions](https://www.sqlite.org/lang_transaction.html).
