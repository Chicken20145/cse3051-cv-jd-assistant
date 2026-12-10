# Hợp đồng API CK08

Base URL demo là `http://127.0.0.1:8000/api/v1`. Schema thực thi nằm ở `/openapi.json`; thử gọi API ở `/docs`. Bảng bên dưới mô tả nhánh A tại mốc 09/12/2026. Các request JSON từ chối trường thừa. Khi demo, chỉ gửi CV mô phỏng và JD đã chuẩn bị cho mục đích kiểm thử.

## Danh tính và quyền

Header `Authorization: Bearer <khóa ngẫu nhiên do seed tạo>`. Không nhận user/role từ request. DB chỉ lưu SHA-256 khóa; khóa hết hạn sau 7 ngày. UI giữ khóa trong bộ nhớ, không localStorage. Đây là xác thực tài khoản demo, chưa có đăng ký/đăng nhập công khai.

| Vai trò | Quyền |
|---|---|
| student | Tạo/đọc CV của mình; xem JD/nguồn; đánh giá cặp của mình; chuẩn bị xác nhận và ứng tuyển mô phỏng |
| reviewer | Tạo JD/nguồn; đọc JD/nguồn; xem ứng tuyển vào JD mình sở hữu; không xem CV tùy ý |
| admin | Xem audit và số đếm tổng hợp; không tự động có quyền xem CV người khác |

Phân công A–B–C–D được ghi ở [kế hoạch nhóm](team-plan.md). Bảng trên mô tả quyền của tài khoản sản phẩm.

## Endpoint

| Method / đường dẫn | Input | Kết quả / mã thành công |
|---|---|---|
| GET `/health` (ngoài base) | Không xác thực | 200: trạng thái API và adapter AI đã gắn hay chưa |
| GET `/me` | Bearer | 200: `id, role` |
| POST `/documents` | `kind,title,text` | 201: tài liệu và chủ sở hữu lấy từ khóa |
| POST `/documents/import` | Multipart: `kind,title,file` | 201: văn bản PDF đã trích xuất |
| GET `/documents` | `kind?`, `limit=20` (1..100), `offset=0` | 200: `items,total,limit,offset` |
| GET `/documents/{id}` | ID | 200; CV khác chủ trả 403 |
| POST `/confirmations` | `cv_id,jd_id` | 201: mã xác nhận, hành động, tham số chuẩn, thời điểm hết hạn; chưa tạo ứng tuyển |
| POST `/applications` | `cv_id,jd_id,confirmation_token` | 201: bản ghi mô phỏng; trùng/gửi lại trả 409 |
| GET `/applications` | phân trang | 200: bản ghi của sinh viên hoặc vào JD của reviewer |
| POST `/tools/execute` | `name,arguments` | 200: công cụ được phép; công cụ ghi dùng cùng cổng xác nhận |
| POST `/evaluations` | `cv_id,jd_id` | 201 khi B gắn adapter hợp lệ; mặc định 503 |
| GET `/evaluations/{id}` | ID, đúng chủ | 200: kết quả cùng phiên bản CV/JD lúc chấm |
| POST `/answers` | `question` (1..2.000 ký tự) | 200 khi adapter hợp lệ; mặc định 503 |
| GET `/audit-events` | admin, phân trang | 200: tác nhân, route/tool, HTTP status và thời gian |
| GET `/metrics` | admin | 200: `cv_count,jd_count,application_count,unit=records` |
| GET `/demo/recommendations/{scenario}` | Bearer, `scenario` thuộc `grounded\|no-match\|insufficient-evidence` | 200: kết quả gợi ý mẫu tổng hợp (chỉ đọc, chưa gọi mô hình) |

`kind` thuộc `cv,jd,source`. Văn bản 1..20.000 ký tự, title 1..200 sau trim; CRLF chuẩn hóa thành LF. PDF tối đa 2 MiB, 30 trang, không mã hóa; sai loại 415, rỗng/hỏng/scan 422, quá dung lượng 413. Không lưu tệp gốc hoặc dùng tên tệp làm đường dẫn. Mã HTTP chung: 401 thiếu/sai/hết hạn khóa; 403 sai quyền; 404 không tồn tại; 409 xác nhận/trùng; 422 input sai; 502 output AI sai; 503 AI chưa sẵn sàng/cloud bị tắt.

Endpoint `/demo/recommendations/{scenario}` chỉ đọc 3 ca mẫu tĩnh (`grounded`, `no-match`, `insufficient-evidence`), không nhận đường dẫn tệp hay URL ngoài và không đưa dữ liệu mẫu vào các endpoint thật. Ca hợp lệ thiếu khóa trả `401`; ca ngoài danh sách (ví dụ `unknown`) trả `422 VALIDATION_ERROR`. Ca `insufficient-evidence` giữ nguyên hạng/điểm và `reason: null`, `evidence: null`.

```json
{"error":{"code":"CONFIRMATION_REQUIRED","message":"Hãy xem và xác nhận đúng cặp CV–JD trước khi ghi."}}
```

## Gợi ý việc làm và phiên bản tin CK08

| Method / đường dẫn | Đầu vào | Kết quả |
|---|---|---|
| POST `/recommendations` | Sinh viên. `skills`, `experience`, `major`, `interest`; tối đa 600 ký tự và 2.000 byte UTF-8 mỗi trường. Có thể kèm `education`, `work_experience` theo schema trong `/docs`. | 200 kèm trạng thái, tối đa 5 tin và mã lượt nếu đã lưu. |
| GET `/recommendations/{id}` | Sinh viên, mã lượt của mình. | 200 trả kết quả lưu lúc chạy. Mã không thuộc người gọi trả 404. |
| GET `/jobs` | Bearer. `limit=20` (1..100), `offset=0`. | 200 `{items,total,limit,offset}` chỉ gồm phiên bản `approved`, công khai và còn hạn mới nhất (`job_id` chuỗi, `version`), tách biệt với `documents.id`. |
| POST `/profiles/from-cv` | Sinh viên. `{cv_id}` (CV thuộc người gọi). | 200 `{cv_id,cv_version,status,profile,evidence,missing,method}` (`ready\|needs_information\|analysis_unavailable`; `sections\|ollama`), chỉ đọc. `sections` tách đoạn liên tiếp theo tiêu đề có/không dấu `:` tới tiêu đề kế tiếp hoặc ranh giới mục cá nhân/liên hệ; fallback `ollama` chỉ nhận phần đã loại PII khi CV ≤ 3.500 byte UTF-8 và kiểm trích dẫn nguyên văn. Mục vượt 600 ký tự/2.000 byte hoặc thiếu nhóm trả `needs_information`; CV quá dài cần Ollama hoặc model lỗi trả `analysis_unavailable` và giữ phần trích hợp lệ (không đảm bảo mọi bố cục CV tự tách đủ). |
| PUT `/cvs/{cv_id}` | Sinh viên, chủ CV. `{title,text,expected_version}`. | 200 `DocumentOut` tăng `version` thêm 1; phiên bản cũ trả `409 VERSION_CONFLICT`, không ghi đè. |
| POST `/cvs/{cv_id}/replace` | Sinh viên, chủ CV. Multipart `title,expected_version,file` (PDF ≤ 2 MiB, ≤ 30 trang, có lớp chữ, ≤ 20.000 ký tự). | 200 `DocumentOut` tăng `version` thêm 1; sai PDF trả 413/415/422, sai phiên bản trả `409 VERSION_CONFLICT`. |
| POST `/job-versions/{job_id}` | Reviewer của bản demo. Nội dung JD, giờ hết hạn ISO 8601 có múi giờ, `salary`, `allowance`, `experience`, `fee`. | 201 tạo một phiên bản. Mã phiên bản và trạng thái do máy chủ sinh. |

Ví dụ hồ sơ đủ đầu vào là `{"skills":"Python, SQL","major":"Công nghệ thông tin"}`. Hồ sơ cần ít nhất một trường ở mỗi nhóm `skills/experience` và `major/interest`. API lấy danh mục, ngưỡng và thời điểm so sánh từ máy chủ. BGE-M3 xếp hạng, Qwen3.5 9B chọn đoạn trích để giải thích. Ngưỡng mặc định **0,70** trong code hiện hành. Ngưỡng **0,63** dùng ở lượt dev cũ để so sánh. B sẽ chốt ngưỡng từ 30 CV dev rồi A mới tích hợp cấu hình cho nghiệm thu.

| Trạng thái | Khi nào trả về |
|---|---|
| `profile_incomplete` | Thiếu ít nhất một nhóm trường. `missing` liệt kê nhóm còn thiếu. |
| `no_eligible_jobs` | Danh mục chưa có phiên bản JD đã duyệt và còn hạn. |
| `no_match` | Có danh mục hợp lệ và mọi tin đều dưới ngưỡng. |
| `embedding_unavailable` | Dịch vụ nhúng không sẵn sàng. |
| `ok` | Có tối đa 5 tin. Mỗi tin có hạng, cosine, mã, phiên bản và trạng thái giải thích. |

Trạng thái giải thích gồm `grounded`, `insufficient_evidence` và `unavailable`. Hai trạng thái cuối giữ điểm, hạng và để `reason/evidence` là `null`. Metadata `education` gồm `status` (`student` hoặc `recent_graduate`), `year` và `is_final_year`. Cả ba khóa phải hiện diện khi gửi `education`; hai khóa sau được phép `null` và bắt buộc là `null` với `recent_graduate`. API giữ các khóa này khi chuyển sang B. `work_experience` gồm `operator` (`eq`, `gt`, `lt`) và `months`. Hai nhóm metadata được lưu cùng lượt. Đầu vào nhúng hiện dùng bốn trường văn bản chuyên môn. Giữ giới tính mô phỏng và quê quán ở dữ liệu đánh giá công bằng, bên ngoài request gợi ý.

Từ cập nhật 09/12, phần giải thích dùng thêm bước kiểm ngữ nghĩa của B sau khi tìm thấy hai đoạn nguyên văn. Chỉ trả `grounded` khi checker trả boolean `supported=true` đúng schema. Checker từ chối thì trả `insufficient_evidence`; lỗi dịch vụ hoặc sai schema thì trả `unavailable`, giữ điểm và hạng. Đây là kiểm chứng lý do cục bộ, không phải kết luận CV đáp ứng toàn bộ JD. Ngưỡng 0,65 trong gói dev 08/12 chưa khóa và chưa thay mặc định 0,70 của API.

Phiên bản mới bắt đầu ở `pending_screening`. Khi đã cấu hình hàm M9 và ngưỡng, backend chỉ nhận kết quả hợp lệ cho đúng mã và phiên bản. Điểm từ ngưỡng trở lên chuyển `held_for_review`, thấp hơn chuyển `pending_approval`. Chưa cấu hình hoặc kết quả lỗi thì giữ `pending_screening`. Bản đã công khai còn hạn vẫn được gợi ý khi bản mới chờ xử lý. Luồng duyệt/chuyển công khai của CK08 cần quyền chuyên viên và phần nối tiếp của nhóm. Hai tin công khai lúc khởi tạo là dữ liệu mô phỏng.

### Chuyển bảng JD sang JSON để nhập thử

A nhập từ sheet `Tin_tuyen_dung`. Giữ mã phiên bản do backend sinh, hạn theo ISO 8601 có múi giờ và ghi riêng nguồn gốc trường bị mô phỏng. Sheet nhãn và nhật ký mã phục vụ đánh giá. Các cột này nằm ngoài phần JSON gửi sang bộ chấm. Xem [data card](data-card.md) để đối chiếu mã cũ và mã mới.

| Excel | JSON và quy tắc |
|---|---|
| Tên vị trí, doanh nghiệp, loại vị trí, mô tả, yêu cầu | `title, employer, job_type, description, requirements`. Mô tả và yêu cầu tối đa 600 ký tự mỗi trường. `requirements` có thêm giới hạn 2.000 byte UTF-8. |
| Địa điểm, thời lượng làm việc, hạn, kênh nộp | `location, work_mode, expires_at, apply_channel`. Cần ít nhất một trong `location` và `work_mode`. Giữ nguyên độ chính xác của ngày nguồn; mốc giờ của fixture cần có quy ước ghi trong data card. |
| Lương, phụ cấp | `salary`, `allowance` theo `Pay`. Trạng thái `specified` cần một hoặc cả hai đầu mút là số nguyên không âm. Quy đổi “2,5 triệu đồng/tháng” thành `2500000`, `currency="VND"`, `period="tháng"`. Với `negotiable` hoặc `not_stated`, bỏ trống đầu mút hoặc gửi `null`. |
| Yêu cầu kinh nghiệm | `experience.status` là `not_required`, `preferred`, `required` hoặc `not_stated`. Điền `min_months` bằng số nguyên không âm khi có mốc tháng và được mô tả là ưu tiên hoặc bắt buộc. Với `not_required` và `not_stated`, bỏ `min_months` hoặc gửi `null`. |
| Khai báo phí và chi tiết | `fee.status` là `yes`, `no` hoặc `unknown`. Trạng thái `yes` cần `note`. Cần phân biệt học phí tự chọn và khoản bắt buộc trong tuyển dụng. |

Nhập thử một JD mô phỏng ở `POST /job-versions/JD-TEST-01` bằng khóa reviewer:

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

Chọn hạn còn hiệu lực theo đồng hồ môi trường test. Launcher hiện không cấu hình screener, nên phản hồi dự kiến của request hợp lệ là `201`, `state=pending_screening`, `published=false`. Để B đo offline, dùng danh mục fixture đã khóa trạng thái, mốc ngày, phiên bản và hash đầu vào. Lượt chạy trên web phải đi qua danh mục được duyệt của backend.

## Luồng ghi bắt buộc

1. Client chọn CV/JD rồi gửi `POST /confirmations` với `{"cv_id":1,"jd_id":3}`.
2. UI hiển thị **parameters backend trả về**, tên CV/JD và hành động. Mã xác nhận chỉ giữ trong bộ nhớ.
3. Người dùng bấm xác nhận; gửi chính xác cặp và mã tới `POST /applications`.
4. Backend kiểm lại người gọi, vai trò, chủ CV, kind, hash tham số + phiên bản, TTL 300 giây, chưa dùng. Kiểm TTL sau khi lấy khóa giao dịch DB. Tạo ứng tuyển và đánh dấu đã dùng trong cùng `BEGIN IMMEDIATE`; UNIQUE chống trùng cặp.
5. Cùng một thao tác gửi 10 lần đồng thời: 1×201 và 9×409, tối đa một dòng DB. Không hỗ trợ replay trả 201; khi lỗi mạng sau ghi hãy đọc `/applications` trước khi thử lại.

Hai công cụ đọc: `{"name":"get_cv","arguments":{"document_id":1}}` và `get_jd` tương ứng ID 3. Công cụ ghi: `create_application`, arguments giống POST applications; thiếu xác nhận trả 409. Không có công cụ SQL, shell, gửi email, cấp quyền hoặc tạo xác nhận cho agent. Chỉ luồng UI trực tiếp gọi `/confirmations`.

### Phần cần hoàn thiện theo SRS v0.2

| Phạm vi | Chuẩn nghiệm thu và việc còn lại |
|---|---|
| UR 02 · tin theo phiên bản | Bản A kiểm đủ trường khi nộp hoặc trả 422. Bổ sung lưu nháp riêng và quyền chuyên viên duyệt. Kiểm phục hồi đúng bản đã xác nhận lưu và hành vi khi V2 chờ hoặc bị từ chối, theo TC-19–TC-21. |
| UR 03 · ứng tuyển | Công cụ ghi của bản A hiện tạo bản ghi ứng tuyển mô phỏng theo `documents.id`, trả 409 cho lượt gửi trùng. SRS yêu cầu công cụ chỉ lưu nháp sau xác nhận, sau đó sinh viên dùng UI để gửi. Cần liên kết theo mã JD gốc và khi gửi lại sau lỗi mạng trả mã, thời điểm của đơn gốc. Đối chiếu TC-07, TC-10–TC-12. |
| UR 04 · khảo sát việc làm | Bổ sung hợp đồng phản hồi theo đợt, thứ tự nhận, chọn phản hồi hợp lệ mới nhất và báo cáo. Xem FR-13–FR-14, TC-22–TC-23 trong [SRS](srs.md). |

## Hợp đồng gắn dịch vụ AI của B

Factory `create_app(database_path, ai=service)` nhận đối tượng Python có hai phương thức đồng bộ:

- `evaluate(cv: dict, jd: dict) -> dict`: trả đúng `EvaluationResult` trong `app/models.py`: score 0..100, criteria có criterion/label/cv_evidence/explanation, suggestions, model_id, rubric_version, mode. Nhãn `met|partial|insufficient_evidence`; bằng chứng của met/partial phải trích nguyên văn từ CV. Backend lưu ID và phiên bản CV/JD tại thời điểm chấm. Thang 0..100 thuộc kết quả chấm cặp, còn `similarity` của gợi ý là cosine.
- `answer(question: str, sources: list[dict]) -> dict`: trả `AnswerOut`. Nguồn chỉ gồm tối đa 10 JD/source được phép, không bao gồm CV. Citation gồm document_id/version/section/quote; bản A chỉ nhận `section="document"` và kiểm quote có thật trong tài liệu đúng phiên bản. `abstained=true` phải có citations rỗng; trả lời phải có citations. **Đây chưa phải RAG phân mảnh cấu trúc M7**; B bổ sung registry section/chunk ổn định và kiểm chứng mục trước khi mở rộng hợp đồng.

B phải đặt timeout hữu hạn, prompt đủ 4 phần và nhiệt độ có lý do; không tự gọi công cụ ghi trong adapter. Timeout/ConnectionError thành 503, schema/JSON lỗi thành 502, không lưu kết quả lỗi. `mode=cloud` hiện bị từ chối; không đọc/gửi khóa OpenRouter. JSON đúng và quote đúng chỉ là kiểm định dạng/nguồn, chưa chứng minh câu trả lời đúng hoặc fairness. Test provider giả chỉ dùng để kiểm hợp đồng, không đóng vai mô hình thật.

Tham khảo chính thức khi triển khai: [FastAPI security](https://fastapi.tiangolo.com/tutorial/security/first-steps/), [testing](https://fastapi.tiangolo.com/tutorial/testing/), [CORS](https://fastapi.tiangolo.com/tutorial/cors/), [SQLite transactions](https://www.sqlite.org/lang_transaction.html).

## Cổng tuyển dụng bổ sung (10/12/2026)

| Endpoint | Vai trò | Mô tả ngắn |
|---|---|---|
| `GET /api/v1/public/jobs` | Công khai (chỉ đọc) | Trả danh mục tin đã duyệt và còn hạn; hỗ trợ lọc server-side `q`, `location`, `job_type` và phân trang `limit`/`offset`. |
| `GET /api/v1/jobs` | Đã đăng nhập | Cùng bộ lọc server-side `q`, `location`, `job_type` và phân trang cho phiên đã đăng nhập. |
| `POST /api/v1/jobs/{job_id}/apply` | `student` | Gửi CV (`cv_id`, `job_version`) tới tin đã duyệt còn hạn; lưu bản chụp `cv_text_snapshot` tại thời điểm nộp, chống trùng `409`. |
| `GET /api/v1/job-applications` | Đã đăng nhập | Sinh viên xem đơn của mình; nhà tuyển dụng xem đơn thuộc tin mình đăng kèm `cv_text_snapshot`; admin xem toàn bộ. |
| `PUT /api/v1/job-applications/{id}/status` | `reviewer` (chủ tin) / `admin` | Cập nhật trạng thái đơn: `submitted`, `reviewing`, `shortlisted`, `rejected`. |
| `GET /api/v1/job-versions` | `reviewer` / `admin` | Xem danh sách phiên bản tin đã nộp cùng trạng thái và điểm sàng lọc M9 (`reviewer` chỉ thấy tin của mình). |
| `POST /api/v1/job-versions/{job_id}/{version}/decision` | `admin` | Duyệt đăng (`approved`) hoặc từ chối (`rejected`) phiên bản tin tuyển dụng. |
