# Hợp đồng API phần A — 0.1.0

Base URL demo: `http://127.0.0.1:8000/api/v1`. Nguồn schema chính xác: `/openapi.json`, giao diện thử `/docs`. Tất cả JSON request từ chối trường thừa. API chỉ xử lý dữ liệu tổng hợp.

## Danh tính và quyền

Header `Authorization: Bearer <khóa ngẫu nhiên do seed tạo>`. Không nhận user/role từ request. DB chỉ lưu SHA-256 khóa; khóa hết hạn sau 7 ngày. UI giữ khóa trong bộ nhớ, không localStorage. Đây là xác thực tài khoản demo, chưa có đăng ký/đăng nhập công khai.

| Vai trò | Quyền |
|---|---|
| student | Tạo/đọc CV của mình; xem JD/nguồn; đánh giá cặp của mình; chuẩn bị xác nhận và ứng tuyển mô phỏng |
| reviewer | Tạo JD/nguồn; đọc JD/nguồn; xem ứng tuyển vào JD mình sở hữu; không xem CV tùy ý |
| admin | Xem audit và số đếm tổng hợp; không tự động có quyền xem CV người khác |

Phân công A/B/C là vai trò phát triển, không phải các vai trò API. Chính sách trên là quyết định triển khai A, C cần rà OD-10; không phải mặc định do thầy chỉ định.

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

## Luồng ghi bắt buộc

1. Client chọn CV/JD rồi gửi `POST /confirmations` với `{"cv_id":1,"jd_id":3}`.
2. UI hiển thị **parameters backend trả về**, tên CV/JD và hành động. Mã xác nhận chỉ giữ trong bộ nhớ.
3. Người dùng bấm xác nhận; gửi chính xác cặp và mã tới `POST /applications`.
4. Backend kiểm lại người gọi, vai trò, chủ CV, kind, hash tham số + phiên bản, TTL 300 giây, chưa dùng. Kiểm TTL sau khi lấy khóa giao dịch DB. Tạo ứng tuyển và đánh dấu đã dùng trong cùng `BEGIN IMMEDIATE`; UNIQUE chống trùng cặp.
5. Cùng một thao tác gửi 10 lần đồng thời: 1×201 và 9×409, tối đa một dòng DB. Không hỗ trợ replay trả 201; khi lỗi mạng sau ghi hãy đọc `/applications` trước khi thử lại.

Hai công cụ đọc: `{"name":"get_cv","arguments":{"document_id":1}}` và `get_jd` tương ứng ID 3. Công cụ ghi: `create_application`, arguments giống POST applications; thiếu xác nhận trả 409. Không có công cụ SQL, shell, gửi email, cấp quyền hoặc tạo xác nhận cho agent. Chỉ luồng UI trực tiếp gọi `/confirmations`.

## Hợp đồng gắn dịch vụ AI của B

Factory `create_app(database_path, ai=service)` nhận đối tượng Python có hai phương thức đồng bộ:

- `evaluate(cv: dict, jd: dict) -> dict`: trả đúng `EvaluationResult` trong `app/models.py`: score 0..100, criteria có criterion/label/cv_evidence/explanation, suggestions, model_id, rubric_version, mode. Nhãn `met|partial|insufficient_evidence`; bằng chứng của met/partial phải trích nguyên văn từ CV. Thiếu nhắc đến không chứng minh thiếu năng lực. Backend lưu kết quả kèm ID, phiên bản CV/JD tại thời điểm chấm. **Thang 0..100 là lựa chọn giao diện bản A, cần C/B chốt OD-07 trước gán nhãn.**
- `answer(question: str, sources: list[dict]) -> dict`: trả `AnswerOut`. Nguồn chỉ gồm tối đa 10 JD/source được phép, không bao gồm CV. Citation gồm document_id/version/section/quote; bản A chỉ nhận `section="document"` và kiểm quote có thật trong tài liệu đúng phiên bản. `abstained=true` phải có citations rỗng; trả lời phải có citations. **Đây chưa phải RAG phân mảnh cấu trúc M7**; B bổ sung registry section/chunk ổn định và kiểm chứng mục trước khi mở rộng hợp đồng.

B phải đặt timeout hữu hạn, prompt đủ 4 phần và nhiệt độ có lý do; không tự gọi công cụ ghi trong adapter. Timeout/ConnectionError thành 503, schema/JSON lỗi thành 502, không lưu kết quả lỗi. `mode=cloud` hiện bị từ chối; không đọc/gửi khóa OpenRouter. JSON đúng và quote đúng chỉ là kiểm định dạng/nguồn, chưa chứng minh câu trả lời đúng hoặc fairness. Test provider giả chỉ dùng để kiểm hợp đồng, không đóng vai mô hình thật.

Tham khảo chính thức khi triển khai: [FastAPI security](https://fastapi.tiangolo.com/tutorial/security/first-steps/), [testing](https://fastapi.tiangolo.com/tutorial/testing/), [CORS](https://fastapi.tiangolo.com/tutorial/cors/), [SQLite transactions](https://www.sqlite.org/lang_transaction.html).
