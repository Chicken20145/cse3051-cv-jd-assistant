# Kiến trúc phần A

```mermaid
flowchart LR
    U[Trình duyệt: dữ liệu tổng hợp] --> A[FastAPI: danh tính và kiểm input]
    A --> G[Quyền sở hữu và cổng xác nhận]
    G --> D[(SQLite: ràng buộc và giao dịch)]
    A --> B[Adapter AI của B: chưa tích hợp]
    B --> V[Kiểm schema, bằng chứng và nguồn]
    V --> D
```

`app/main.py` đăng ký route, schema lỗi, CORS, audit và kết nối AI. `models.py` định nghĩa input/output và cấm trường thừa. `security.py` giữ kiểm quyền + cổng ghi chung cho cả API trực tiếp và tool. `db.py` quản lý kết nối, FK, schema/giao dịch. `seed.py` sinh dữ liệu tái lập và khóa ngẫu nhiên; `data_quality.py` kiểm 4 nhóm lỗi. UI một trang, không framework/frontend build, dùng textContent để hiển thị dữ liệu không đáng tin cậy.

| Bảng | Quan hệ và ràng buộc chính |
|---|---|
| users | PK id; CHECK role; UNIQUE token_hash; thời điểm hết hạn khóa |
| documents | PK; FK owner_id → users; CHECK kind/độ dài/version; ID + version cho nguồn |
| confirmations | PK hash mã; FK user; CHECK action/used; hash action+CV/JD+version, hết hạn |
| applications | FK user/CV/JD; UNIQUE user_id,cv_id,jd_id; chỉ tạo trong cổng ghi |
| evaluations | FK user/CV/JD; snapshot cv_version/jd_version và JSON schema hợp lệ; không trả version hiện tại thay version lúc chấm |
| audit_events | FK actor nullable; route/tool allowlist, status, thời gian; không body/khóa/nội dung CV |

Mỗi kết nối bật `foreign_keys`, timeout và WAL. Giao dịch `BEGIN IMMEDIATE` + UNIQUE đảm bảo tính duy nhất giữa các kết nối/tiến trình, không phụ thuộc Python lock. Đổi tham số, người dùng, phiên bản nguồn, hết hạn hoặc phát lại đều phải xin xác nhận mới.

Trust boundaries: browser/input PDF; dữ liệu trong CV/JD; output adapter/model; ranh giới DB; Git và artifacts. Quyền không dựa vào prompt hoặc điểm tin cậy model. Không expose shell/SQL tùy ý. Không fetch URL do người dùng nhập. Không public deployment hoặc cloud trong bản này. B cần bổ sung Ollama/RAG/M9, registry nguồn theo mục và giới hạn lời gọi model; C cần xác nhận rubric, lưu giữ và tập đánh giá.
