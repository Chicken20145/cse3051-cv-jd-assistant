# Hồ sơ nhóm CK08

**C** tổng hợp hồ sơ. A, B và D xác nhận phần việc của mình bằng commit, PR, kết quả chạy hoặc tệp bàn giao. D tham gia từ 04/12/2026. Ghi đúng thời gian tham gia của từng người trong cam kết và nhật ký. Dùng thông tin thành viên và mẫu chính thức do giảng viên yêu cầu khi nộp.

## 1. Hồ sơ cần lập từ thực tế

| Hồ sơ | Nội dung mỗi bản ghi | Cách lưu |
|---|---|---|
| Cam kết nhóm | A–B–C–D, đầu việc, mốc tham gia, cách duyệt và xác nhận của từng người | `docs/team/cam_ket.md` khi có thông tin xác nhận |
| Ít nhất 4 biên bản họp | Thời gian thật, người tham dự, việc đã quyết, người làm, hạn và liên kết bằng chứng | `docs/team/hop_01.md` đến `hop_04.md` sau các buổi họp |
| 3 nhật ký tuần | Công việc và kết quả từng thành viên, commit/PR, vướng mắc và việc tiếp theo | `docs/team/tuan_01.md` đến `tuan_03.md` |
| Đánh giá chéo | Theo mẫu giảng viên và đóng góp có bằng chứng | Nộp riêng. Chỉ đưa thông tin tổng hợp phù hợp vào hồ sơ dùng chung. |
| Khai báo AI | Công cụ/model, đầu việc, phần giữ lại, người kiểm chứng, file hoặc kết quả test | [Khai báo AI](khai_bao_ai.md) |

Các đường dẫn dưới `docs/team/` là tên dự kiến khi tạo hồ sơ thật. [Kế hoạch nhóm](team-plan.md) xác định người phụ trách từng việc, [checklist](teacher-checklist.md) cho biết mục nào còn chờ.

## 2. Minh chứng cần thu theo người

| Người | Minh chứng có thể bàn giao |
|---|---|
| **A** | PR và log CI, API và giao diện, thử phân quyền/cổng ghi, nhập dữ liệu, kết quả chạy máy sạch và bản phát hành |
| **B** | Phiên bản model và cấu hình, lần chạy dev/holdout của Top 5 và M9, log giải thích và hỗ trợ chạy M7 |
| **C** | URD/SRS, data card, danh mục và phiên bản dữ liệu, bảng gán nhãn, chấm Top 5, đối chiếu SQL, quản trị và ROI |
| **D** | Phiếu 5 câu thử M7, tập dev và tập giữ riêng đã đóng phiên bản, báo cáo truy xuất/trích dẫn/từ chối và các ca sai |

Mỗi minh chứng nên có mã yêu cầu hoặc ca kiểm thử, ngày chạy, người xác nhận, nhánh/commit, phiên bản dữ liệu, cấu hình, kết quả và liên kết tệp. Ghi trạng thái **chờ đo** nếu hiện mới có kịch bản. Giữ số liệu cá nhân, khóa truy cập và nhận xét đánh giá chéo trong nơi nộp phù hợp.

## 3. Mười câu hỏi dự kiến khi bảo vệ

1. Ai dùng web và mỗi vai được làm gì? Đối chiếu [API](api.md).
2. Backend kiểm quyền và xác nhận ghi một lần bằng cách nào? Chỉ vào [đặc tả](../spec.md) và bằng chứng test.
3. Khi nhiều yêu cầu ghi đồng thời, nhóm kiểm trùng thế nào? Trình bày ca đồng thời trong [đánh giá](evaluation.md).
4. Nhóm chứng minh test có trước code như thế nào? Dùng commit `186bd43` và [bằng chứng test-first](evidence/test-first.md).
5. Vì sao phiên bản JD mới chờ sàng lọc, và khi nào web dùng phiên bản đó? Dùng [API phiên bản JD](api.md) và [mã nguồn](../app/ck08_jobs.py).
6. Top 5 được đo thế nào khi hệ thống trả ít hơn năm tin? Trình bày theo [hợp đồng UR01](metrics.md) và số đo đã xác nhận.
7. Vì sao cần khóa ngưỡng trước khi dùng tập giữ riêng, và UR05 so sánh những nhóm nào? Dùng [SRS](srs.md) và cấu hình có phiên bản.
8. RAG xử lý câu hỏi thiếu nguồn ra sao, và mẫu số `Recall@3` gồm những câu nào? Dùng bộ câu hỏi của D và [hợp đồng chỉ số](metrics.md).
9. Vì sao M9 cần cả số giữ đúng và số giữ nhầm? Trình bày TC-16, chi phí FN/FP và [ROI](roi.md).
10. Những giới hạn nào cần nói rõ khi demo và lúc nào phải dừng thử? Đối chiếu [đánh giá](evaluation.md) và [hồ sơ quản trị](ho_so_quan_tri.md).

Chọn tối đa 10 slide và một video dự phòng 3–5 phút có phụ đề. Mỗi thành viên tập giải thích phần của mình và mối nối với phần người khác.
