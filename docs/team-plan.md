# Kế hoạch Triển khai Nhóm 3 Tuần (CSE3051)

> **Lưu ý:** Dùng mốc tương đối theo ngày (`Ngày 1–21`) vì hạn nộp chính thức chưa xác nhận (`OD-09`). Mọi biên bản họp, nhật ký tuần và đánh giá chéo là hồ sơ thật do **C** sở hữu; tài liệu này không thay thế biên bản thật và không ghi nhận việc chưa làm là đã xong.

## 1. Phân công cố định (Tách biệt A / B / C)
- **A (16 GB RAM hệ thống):** Web UI, FastAPI, SQLite/ràng buộc DB, xác thực/phân quyền, cổng xác nhận ghi, log, seed/DB, Git/CI, ZIP/`v1.0`. *(Đã ủy quyền soạn khung nháp `docs/srs.md` v0.1 và ghi nhận test-first `186bd43`; A chỉ giữ phạm vi của A).*
- **B (24 GB RAM hệ thống):** Ollama (9B trên B, dự phòng 4B cho A), chấm điểm CV–JD, RAG cấu trúc có trích dẫn, mô hình ngưỡng M9, đo độ trễ AI.
- **C (Chủ SRS & Đánh giá):** Hoàn thiện SRS, chốt thang điểm/đơn vị chi phí (`OD-05`, `OD-07`), đối chiếu trang đề tài (`OD-08`), dữ liệu vàng & gán nhãn, kiểm thử SQL đối chiếu tay, `ho_so_quan_tri.md`, `roi.md`, biên bản/nhật ký/đánh giá chéo.

## 2. Trạng thái đã có tại snapshot (`23/11/2026`)
- `docs/srs.md` (v0.1 nháp), `spec.md` (đặc tả phần A), `tests/test_api.py` (40 ca chấp nhận ghi nhận trước triển khai tại commit `186bd43`), `docs/evidence/test-first.md`, khung `docs/khai_bao_ai.md`.
- **Chờ hoàn thiện:** Triển khai API (Codex/A), tích hợp AI/RAG/M9 (B), dữ liệu vàng & hồ sơ nhóm (C).

## 3. Lộ trình 3 tuần (Theo ngày tương đối)

| Giai đoạn | Thành viên A | Thành viên B | Thành viên C | Đầu ra / Mốc kiểm soát |
|---|---|---|---|---|
| **Tuần 1: Ngày 1–3** | Hoàn thiện API FastAPI + SQLite + cổng xác nhận ghi + test API xanh; dựng CI chạy pytest trên PR; mời GV & bật bảo vệ `main`. | Kiểm tra môi trường Ollama 24 GB (9B) và cấu hình dự phòng 4B; chốt `OD-06`. | Đối chiếu trang đề tài (`OD-08`); rà `docs/srs.md`; chốt `OD-07`, `OD-09`, `OD-10`. | API chạy được; CI xanh; `OD-07`..`OD-10` chốt; Biên bản họp #1. |
| **Tuần 1: Ngày 4–7** | Viết script sinh dữ liệu tổng hợp tái lập + 4 kiểm tra chất lượng (`DR-02`); hoàn thiện UI cơ bản kết nối `/docs`. | Triển khai prompt 4 phần chấm CV–JD (`FR-02`, `FR-03`) và chế độ lỗi an toàn (`FR-09`). | Soạn dữ liệu nguồn 4–6 tài liệu, 8 JD, 20 CV tổng hợp; bắt đầu gán nhãn dev (10 cặp) & 20 câu RAG dev. | Seed tái lập; UI cơ bản; Nhật ký tuần 1; Biên bản họp #2. |
| **Tuần 2: Ngày 8–11** | Tích hợp luồng AI từ B qua API/UI giữ nguyên kiểm tra quyền & xác nhận ghi; hỗ trợ A/C truy vấn SQL thống kê. | Triển khai RAG cấu trúc có trích dẫn & ngưỡng từ chối (`FR-04`, M7); kiểm tra bộ 10 tác vụ M8 cùng A. | Khóa tập dev/holdout (tránh gần trùng); hoàn thành `>=20` câu vàng trả lời được + `>=10` ngoài phạm vi; rà `ho_so_quan_tri.md`. | RAG cục bộ chạy ổn; hoàn tất bộ gold; Biên bản họp #3. |
| **Tuần 2: Ngày 12–14** | Đo độ trễ phía API/UI (`OD-03`); chạy thử nghiệm đồng thời 10 luồng thực tế; kiểm tra log sạch bí mật. | Chạy đánh giá dev M7 (`Recall@3`) & M9 (chọn ngưỡng `t`), khóa `t` trước holdout; đo độ trễ model (`OD-03`). | Chốt `OD-04`, `OD-05`; đối chiếu SQL tính tay mẫu nhỏ (`NFR-04`); cập nhật `docs/roi.md` và `docs/metrics.md`. | Ngưỡng `t` khóa trên dev; SQL khớp tính tay; Nhật ký tuần 2. |
| **Tuần 3: Ngày 15–17** | Rà toàn bộ PR (`<200` dòng, đủ 5 mục), `README <=5` lệnh trên máy sạch; kiểm tra CORS/security. | Chạy đánh giá holdout nguyên trạng cho M7 & M9; kiểm tra injection M8 thực tế (`0` ghi trái phép trong tập chạy). | Tổng hợp kết quả đo thật vào `docs/metrics.md`, `docs/roi.md`, `docs/data-card.md`; cập nhật `docs/khai_bao_ai.md`. | Có số đo holdout thật; đủ hồ sơ M5/M6; Biên bản họp #4. |
| **Tuần 3: Ngày 18–21** *(Tích hợp & Demo)* | Tích hợp cuối, đóng băng mã, tạo tag `v1.0` khi nghiệm thu và xuất ZIP sạch (không `.env`/bí mật/DL thật). | Hỗ trợ quay demo kịch bản AI/RAG/M9 và kiểm tra tái lập kết quả. | Hoàn thiện `<=10` slide + `10` câu hỏi bảo vệ; quay/phụ đề video 3–5 phút; nộp nhật ký tuần 3 & đánh giá chéo riêng. | Tag `v1.0`, ZIP sạch, video 3–5 phút, slide bảo vệ sẵn sàng. |
