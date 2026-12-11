# CK08 — Kết nối thực tập và việc làm

Dự án học phần CSE3051. Hệ thống quản lý CV, gợi ý việc làm, kiểm duyệt tin tuyển dụng, ứng tuyển có xác nhận và khảo sát tình hình việc làm. Bản hiện hành dùng FastAPI, SQLite và các mô hình cục bộ.

## Tài liệu yêu cầu hiện hành

- [URD v0.4](docs/urd.md), [bản Word](docs/requirements/URD_CSE3051_CK08_v0.4.docx).
- [SRS v0.4](docs/srs.md), [bản Word](docs/requirements/SRS_CSE3051_CK08_v0.4.docx).
- [Hợp đồng API](docs/api.md), [ca kiểm thử](spec.md), [cấu hình mô hình](docs/ai-integration.md).

## Khởi động

Cần Python 3.13. Để dùng AI, chuẩn bị Ollama tại `127.0.0.1:11434` với `bge-m3:latest` và mô hình Qwen đã cài. Cấu hình nghiên cứu dùng `qwen3.5:9b`; máy ít tài nguyên có thể chọn `qwen2.5:3b` và phải ghi đúng cấu hình khi đo.

Chạy năm lệnh sau từ thư mục dự án trên Windows:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-ai.lock
.\.venv\Scripts\python.exe -m app.run --database var/portal.sqlite3 --prepare-only
.\.venv\Scripts\python.exe scripts/manage_accounts.py create-admin --database var/portal.sqlite3 --username admin
.\.venv\Scripts\python.exe -m app.run --database var/portal.sqlite3 --port 8000 --local-ai --explain-model qwen3.5:9b --m9-model models/ck08-20261210/m9_vi_v2_remake.joblib
```

Linux/macOS dùng `.venv/bin/python`. Mở [trang web](http://127.0.0.1:8000/) hoặc [tài liệu API](http://127.0.0.1:8000/docs). Lệnh tạo quản trị viên hỏi mật khẩu trực tiếp, không đưa mật khẩu vào tham số. Sinh viên và nhà tuyển dụng tự đăng ký; giao diện không cho tự chọn quyền quản trị.

Khởi động thường không chèn dữ liệu mẫu. Có thể bỏ `--local-ai` khi chỉ kiểm tra nghiệp vụ web; hỏi đáp lúc đó báo chưa sẵn sàng. Không dùng tùy chọn `--demo` trong dữ liệu vận hành. Thư mục `var/` chứa dữ liệu cục bộ và không được đưa vào Git.

## Cấu hình đã tích hợp

| Thành phần | Cấu hình | Phạm vi đã xác nhận |
|---|---|---|
| Gợi ý | BGE-M3, cosine tối thiểu 0,65, tối đa năm tin | API, ngưỡng, trích dẫn và các trạng thái lỗi đã được kiểm thử. Điểm cosine không phải xác suất phù hợp. |
| Hỏi đáp | RAG v2, ba đoạn, ngưỡng 0,50, sinh và kiểm chứng hai lượt | Chỉ dùng JD/nguồn được phép; giữ đúng tài liệu, phiên bản và đoạn trích. |
| Sàng lọc | `ck08-m9-vi-clean-word-v2`, ngưỡng 0,302242 | Nạp trọng số có kiểm SHA-256; giữ tin chờ khi không có kết quả hợp lệ. |
| Xếp hạng lại | Adapter LoRA, mô hình nền `BAAI/bge-reranker-v2-m3` | Nạp tùy chọn từ tệp cục bộ. Chưa kiểm chứng suy luận đầy đủ trên máy tích hợp. Không đồng nhất với cấu hình Qwen strict trong báo cáo thử nghiệm. |

Trọng số bàn giao được giữ tại `models/ck08-20261210`; mã băm ở `ck08/b_artifacts.json`. Không tự tải mô hình nền, thay ngưỡng theo kết quả giữ riêng hoặc ghi kết quả đo chưa được thực hiện.

## Kiểm tra và đóng gói

```powershell
.\.venv\Scripts\python.exe -m pytest -q --tb=short
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m app.data_quality
.\.venv\Scripts\python.exe scripts/backup_restore.py backup --source var/portal.sqlite3 --backup-dir var/backups
.\.venv\Scripts\python.exe scripts/build_release.py --repo . --output-dir var/release --version v1.0.0-rc.2
```

Bản ZIP loại dữ liệu vận hành, môi trường, khóa và bí mật; có manifest và SHA-256. Khôi phục sang tệp mới theo [hướng dẫn vận hành](docs/deployment.md), không ghi đè cơ sở dữ liệu đang dùng.

## Đánh giá và bàn giao

Bộ làm việc hiện có 62 CV (30 phát triển, 30 giữ riêng, hai ca thiếu dữ liệu) và 320 tin (280 nhãn hợp lệ, 40 kịch bản rủi ro). Các phép đo trên dev, OOF và tập giữ riêng phải báo riêng. Tiêu chí 105/150 gợi ý đúng và các mốc sàng lọc/công bằng trong SRS chưa được xem là đạt chỉ vì phần mềm đã chạy.

Mã nguồn được tập hợp vào một nhánh tích hợp để đưa về `main`. Chỉ hợp nhất sau các điều kiện bảo vệ nhánh; không tự xóa nhánh còn thay đổi chưa được bảo toàn. Xem [checklist](docs/teacher-checklist.md) để đối chiếu bằng chứng.
