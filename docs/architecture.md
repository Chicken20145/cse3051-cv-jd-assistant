# Kiến trúc CK08

Ứng dụng demo chạy trên máy nhóm. Trình duyệt gọi trực tiếp FastAPI cùng origin, SQLite giữ dữ liệu và Ollama chạy ở cổng `11434`. Dữ liệu dùng trong buổi demo là dữ liệu mô phỏng.

```mermaid
flowchart LR
    U["Web sinh viên, reviewer và admin"] --> API["FastAPI xác thực và kiểm tra quyền"]
    API --> DOC["CV, tài liệu, công cụ và nhật ký"]
    DOC --> DB[("SQLite")]
    API --> REC["Gợi ý Top 5"]
    DB -->|"JD đã duyệt, còn hạn"| REC
    REC --> EMB["Ollama BGE-M3 xếp hạng"]
    REC --> EXP["Qwen chọn đoạn trích"]
    REC -->|"Kiểm phiên bản, hạng và đoạn trích"| DB
    API --> JOB["Nộp phiên bản JD"]
    JOB --> M9["Cổng M9, chờ gắn bộ chấm"]
    JOB --> DB
    API -.-> QA["Chấm cặp và hỏi đáp qua adapter"]
```

## Những luồng đã có trong nhánh A

| Luồng | Thành phần | Hành vi |
|---|---|---|
| Đọc và nhập CV, JD, tài liệu | [app/main.py](../app/main.py), [app/models.py](../app/models.py) | Nhận văn bản hoặc PDF có chữ. CV có chủ sở hữu. Công cụ đọc dùng cùng kiểm tra quyền với API. |
| Gợi ý | [app/ck08_recommendations.py](../app/ck08_recommendations.py), [ck08/recommend.py](../ck08/recommend.py) | Lấy phiên bản JD đã được duyệt và còn hạn, dùng BGE-M3 để tính cosine. Qwen chọn đoạn trích có sẵn ở hai phía. Backend kiểm hạng, phiên bản và đoạn trích trước khi trả. |
| Nộp phiên bản JD | [app/ck08_jobs.py](../app/ck08_jobs.py) | Reviewer nộp bản mới. Hệ thống giữ ở `pending_screening` đến khi nhận được kết quả M9 hợp lệ. Kết quả hợp lệ đưa sang `held_for_review` hoặc `pending_approval`; bước duyệt sau sàng lọc còn cần tích hợp. |
| Ghi ứng tuyển mô phỏng | [app/security.py](../app/security.py), [app/main.py](../app/main.py) | Backend cấp mã xác nhận cho đúng người, hành động và phiên bản CV/JD. Ghi ứng tuyển và dùng mã trong cùng giao dịch. |
| Chấm cặp và hỏi đáp | [app/main.py](../app/main.py) | Có hợp đồng adapter và kiểm tra dữ liệu trả về. Launcher nhánh A chưa gắn adapter cho hai route này. Commit `18e894b` trên nhánh B có phần tích hợp Ollama và RAG để đưa qua PR. |

Mỗi lượt gợi ý lưu hồ sơ đã chuẩn hóa, danh sách mã và phiên bản JD, điểm, trạng thái giải thích và thông tin cấu hình trả về. Khi phần giải thích thiếu căn cứ hoặc Qwen lỗi, API giữ tin và hạng. Khi BGE-M3 không dùng được, API trả trạng thái lỗi nhúng để web báo đúng tình huống.

Adapter M7 ở `18e894b` chia mỗi nguồn thành tối đa 16 đoạn, mỗi đoạn tối đa 360 ký tự. Adapter dùng ngưỡng thử `0,40`, trả trích dẫn ở mức `section="document"` và chưa trả điểm truy xuất `s` trong hợp đồng HTTP. Trước TC-26, B bổ sung chia theo cấu trúc, mã mục và phiên bản, lưu điểm truy xuất để chọn ngưỡng trên dev. D kiểm câu trả lời, nguồn và từ chối ngoài phạm vi. Xem [SRS](srs.md) và [chỉ số](metrics.md).

## SQLite và kiểm soát quyền

| Bảng | Quan hệ và ràng buộc chính |
|---|---|
| `users` | Khóa chính, hash khóa truy cập duy nhất, vai trò hợp lệ, hạn khóa. |
| `documents` | Khóa ngoại chủ sở hữu, loại `cv/jd/source`, độ dài và phiên bản. |
| `confirmations` | Hash mã làm khóa chính, người dùng, hành động, hash tham số và phiên bản, hạn dùng, cờ đã dùng. |
| `applications` | Tham chiếu người dùng, CV và JD trong `documents`. Ràng buộc duy nhất theo bộ ba. |
| `evaluations` | Lưu người gọi, CV/JD, phiên bản của hai tài liệu khi chấm và JSON kết quả đã kiểm tra. |
| `job_versions` | Khóa chính gồm mã và phiên bản, chủ sở hữu, hạn, trạng thái, dữ liệu và kết quả sàng lọc. |
| `recommendation_runs` | Chủ lượt, thời điểm, JSON hồ sơ, danh mục phiên bản và kết quả. |
| `audit_events` | Tác nhân nếu có, hành động, mã HTTP và thời điểm. Log lưu thông tin tối thiểu. |

`documents` phục vụ tài liệu chung và ứng tuyển mô phỏng. `job_versions` phục vụ danh mục CK08. Việc nối mã JD từ Top 5 sang ứng tuyển qua hai bảng này cần được kiểm thử khi tích hợp luồng đầy đủ. SRS v0.2 yêu cầu tách nháp do agent tạo khỏi đơn do sinh viên gửi và bảo toàn mã đơn gốc khi gửi lại. Lược đồ khảo sát, phản hồi và báo cáo theo đợt của UR 04 thuộc bước triển khai tiếp theo.

SQLite bật khóa ngoại, WAL và timeout. Cổng ghi dùng `BEGIN IMMEDIATE` kết hợp khóa duy nhất để xử lý gửi trùng. Danh tính lấy từ khóa truy cập và DB. CV, JD, PDF, tài liệu nguồn và đầu ra mô hình được xử lý như dữ liệu đầu vào. API chỉ chấp nhận công cụ nằm trong danh sách cho phép.

## Ranh giới dữ liệu kiểm thử

A ánh xạ Excel sang schema API trong cơ sở dữ liệu test. B dùng danh mục có phiên bản và thời điểm đánh giá cố định khi thử Top 5. C giữ nhãn, bảng đối chiếu mã và tập nghiệm thu riêng khỏi đầu vào mô hình. D giữ câu hỏi nghiệm thu M7 riêng khỏi câu hỏi dùng chỉnh ngưỡng. Các quyết định và số đo được lưu theo [data card](data-card.md), [hợp đồng API](api.md) và [checklist](teacher-checklist.md).
