# Bảng kiểm Nghiệm thu & Bàn giao Giảng viên (CSE3051)

> **Cập nhật `23/11/2026`:** Phần A đã có API/UI/SQLite/cổng ghi, 60 ca test qua tại máy, seed và 4 kiểm tra dữ liệu, tài liệu và cấu hình CI. Test-first gốc tại `186bd43`. CI/branch protection kiểm trực tiếp và ghi ở `docs/evaluation.md`. Chưa tích hợp AI, chưa mời GV và chưa nghiệm thu toàn bộ rubric.

## Theo dõi ghép gợi ý CK08 — 26/11/2026

- [x] **B:** Bàn giao 3 kết quả mẫu: có tin kèm lý do, không có tin đạt ngưỡng, có tin nhưng thiếu căn cứ giải thích.
- [x] **A:** Nối 3 kết quả mẫu vào API có đăng nhập và mục **Gợi ý việc làm** trên web. Điểm, hạng và trạng thái giữ nguyên theo JSON của B. Xem [hợp đồng API](api.md) và [ba JSON](../app/recommendation_samples.json).
- [x] **A:** Kiểm tra độc lập 69 test qua tại máy. Thử trên Chrome cả 3 ca, lỗi tải gợi ý, đổi lựa chọn khi đang tải và xóa kết quả khi đăng xuất. Test của lát này được ghi trước mã triển khai tại `d2bc7de`.
- [x] **A + B:** Đã chốt cấu trúc JSON cho một phiên bản tin tuyển dụng, gồm lương, phụ cấp và kinh nghiệm.
- [x] **A:** Nối gợi ý thật qua API và web. Chrome chạy qua BGE-M3 với tin mẫu, bộ test local 77 ca. Tin thiếu yêu cầu không được nộp vào danh mục.
- [x] **A:** Nộp JD theo phiên bản. Test ngưỡng, phản hồi sai phiên bản và luồng chờ sàng lọc.
- [ ] **A + B:** Thử giải thích bằng Qwen 9B, chốt trường đầu vào M9 và nối bộ chấm JD tiếng Việt.
- [ ] **B + C:** Chọn và khóa ngưỡng gợi ý trên tập dev, sau đó chấm Top 5 trên 30 hồ sơ giữ riêng và đo công bằng theo SRS.
- [ ] **B + C:** Chạy TC-26 trên bộ câu hỏi RAG giữ riêng. Kết quả pilot của B dùng cho kiểm tra kỹ thuật.

## 1. Khoảng trống đầu vào chưa có tại snapshot
- Nội dung **starter ZIP** của giảng viên: chưa cung cấp trong repo.
- **Trang đề tài chi tiết** và yêu cầu trọng tâm bổ sung: chưa đối chiếu (`OD-08` trong `docs/srs.md`).
- **Họ tên thành viên, mã nhóm, hạn nộp chính thức**: chưa xác nhận (`OD-09`).

## 2. Đối chiếu Rubric M1–M9 (Nghĩa vụ GV vs Lựa chọn nhóm)

| Mục | Nguồn | Yêu cầu cốt lõi | Sở hữu | Bằng chứng dự kiến | Trạng thái thực tế |
|---|---|---|---|---|---|
| **M1** | GV bắt buộc | Ollama cục bộ; prompt 4 phần; nhiệt độ có giải thích; an toàn khi lỗi/tắt | B (AI), A (fallback API) | Mã nguồn AI, `docs/srs.md` (`NFR-01`, `FR-09`) | Chờ triển khai |
| **M2** | GV bắt buộc | Web UI; `/docs`; SQLite `PK/UNIQUE/CHECK/FK`; HTTP đúng; CORS không `*` | A | `spec.md`, tests/, app/, docs/evaluation.md | API đã test; luồng UI được thử trên trình duyệt; chờ nghiệm thu nhóm |
| **M3** | GV bắt buộc | `spec.md` bảng ví dụ/biên; `>=15` test trước code; `>=1` thử nghiệm đồng thời/metamorphic | A, C | 40 ca trong commit `186bd43` trước app/; hiện60 ca; docs/evidence/test-first.md | Test máy A xanh; 10 luồng đúng1 bản ghi; C rà bằng chứng |
| **M4** | GV bắt buộc | GitHub chung; CI mọi PR; bảo vệ `main` (PR+CI+1 duyệt); PR `<200` dòng đủ 5 mục; `AGENTS.md` | A, B, C | AGENTS.md, cấu hình GitHub, CI và PR sửa workflow | Đã bảo vệ main (CI+1review, kể cả admin); PR sửa YAML đang kiểm CI, chưa merge; chưa có username mời GV/B/C |
| **M5** | GV bắt buộc | Dữ liệu seed tái lập + data card; 4 kiểm tra CL; hợp đồng chỉ số; SQL đối chiếu tay; biểu đồ từ `0` | A (seed/DB), C (gán nhãn/đối chiếu) | app/seed.py, app/data_quality.py, admin metrics, docs/data-card.md, docs/metrics.md | Seed2CV/2JD,4kiểm tra; SQL đếm khớp2/2/0 do Codex tính, C chưa xác nhận; gold/chỉ số AI chờ B/C |
| **M6** | GV bắt buộc | Hồ sơ quản trị ~1 trang; `roi.md` theo chi phí lỗi & tiêu chí dừng | C | `docs/ho_so_quan_tri.md`, `docs/roi.md` | Mới có bản nháp chờ C chốt |
| **M7** | Nhóm chọn | RAG cấu trúc có trích dẫn; ngưỡng từ chối đo được; `Recall@k` trên `>=20` câu vàng | B (RAG), C (gold set) | `docs/metrics.md`, báo cáo dev/holdout | Chờ dữ liệu vàng C & triển khai B |
| **M8** | Nhóm chọn | Phân quyền theo hậu quả; cổng xác nhận viết trong code; tham số tối giản; log; `>=10` tác vụ cấm/tiêm nhiễm; `0` ghi trái phép **trong tập chạy** | A (cổng/log), B (tool/prompt) | tests/test_api.py, tests/test_integration_boundaries.py, docs/evaluation.md | Cổng/API đã test,0ghi trái phép trong ca đã chạy; chưa kiểm model/tool thực tế |
| **M9** | Nhóm chọn | Chọn ngưỡng `t` theo `C_FN*FN + C_FP*FP` trên dev; khóa trước holdout; không thêm ML/cron ngoài phạm vi | B (mô hình), C (chi phí/đánh giá) | `docs/roi.md`, `docs/metrics.md`, cấu hình `t` | Chờ dữ liệu dev/holdout và đơn vị chi phí `OD-05` |
| **M10** | Không chọn | Không chọn thành phần M10; vẫn bắt buộc video demo 3–5 phút | A, B, C | `docs/srs.md` mục 4 | Video chưa thực hiện |

## 3. Tám nhóm bàn giao bắt buộc của giảng viên (`PR-01`..`PR-08`)

| Nhóm | Yêu cầu bàn giao | Sở hữu | Đường dẫn / Hiện vật | Trạng thái |
|---|---|---|---|---|
| 1. GitHub & đóng góp | Mời GV vào repo; đóng góp thật từ cả 3 thành viên; `README` sạch máy `<=5` lệnh | A, B, C | README.md có5lệnh, GitHub repo riêng tư | Chờ username mời GV/B/C và đóng góp thật; cần B chạy máy còn lại |
| 2. Phát hành & ZIP | Tag `v1.0` **chỉ khi nghiệm thu** trước hạn; ZIP loại `.env`, `node_modules`, dữ liệu thật, bí mật | A | Tag `v1.0`, gói ZIP | Chờ |
| 3. Dữ liệu & Card | Script sinh dữ liệu + `seed` tái lập (hoặc nguồn hợp lệ) và `data card` | A, C, B | docs/data-card.md, app/seed.py | Đã có dữ liệu smoke; C cần chốt và bổ sung tập đánh giá |
| 4. Tài liệu kỹ thuật | SRS, `spec.md`, kiến trúc, đánh giá, hợp đồng chỉ số, hướng dẫn cài đặt & sử dụng | C, A, B | `docs/srs.md` (nháp), `spec.md`, `docs/metrics.md` (nháp) | Đang soạn |
| 5. Quản trị & ROI | `ho_so_quan_tri.md` và `roi.md` theo mẫu GV | C | `docs/ho_so_quan_tri.md`, `docs/roi.md` | Bản nháp chờ C |
| 6. Hồ sơ nhóm & AI | Cam kết nhóm; `>=4` biên bản họp; `3` nhật ký tuần; đánh giá chéo nộp riêng; `docs/khai_bao_ai.md` | C, A, B | `docs/khai_bao_ai.md` (đã tạo khung), hồ sơ nhóm | Chờ C lập biên bản/nhật ký thật |
| 7. Video dự phòng | Video demo **3–5 phút** có phụ đề | A, B, C | Tệp video ngoài repo/link | Chờ |
| 8. Bảo vệ đồ án | `<=10` slide + `10` câu hỏi dự kiến gắn bằng chứng; cả 3 thành viên giải thích được | A, B, C | Bộ slide & Q&A | Chờ |
