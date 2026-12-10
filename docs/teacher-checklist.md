# Checklist nghiệm thu và bàn giao CK08

Cập nhật ngày 09/12/2026. Mục đã đánh dấu có bằng chứng cho phạm vi ghi trên dòng. Trạng thái nghiệm thu từng thành phần được theo dõi ở mục 2. Dùng [SRS](srs.md) để xem điều kiện đạt, [kế hoạch nhóm](team-plan.md) để xem người phụ trách và thứ tự công việc.

## 1. Theo dõi việc tích hợp và nghiệm thu

### Web, API và Top 5

- [x] **B** bàn giao ba kết quả mẫu gồm có gợi ý kèm lý do, không có tin đạt ngưỡng và có tin nhưng thiếu căn cứ giải thích.
- [x] **A** nối ba ca mẫu với [API](api.md) và giao diện có đăng nhập. Bản thử đó có 69 test local; thử luồng trên Chrome và có commit test trước triển khai tại `d2bc7de`.
- [x] **A + B** chốt JSON phiên bản JD, bao gồm lương, phụ cấp và kinh nghiệm. **A** nối BGE-M3 với web trên tin mẫu, kiểm tra nộp JD theo phiên bản và trạng thái chờ sàng lọc. Mốc kiểm local của lát này là 77 test.
- [x] **B + C** đối chiếu lọc điều kiện bắt buộc trên bộ dev cũ. Gợi ý sai giảm từ 16 xuống 13, số gợi ý đúng giữ ở 3/50 theo cách tính UR01. C đã bổ sung nhãn cho cặp mới `SV06 × TIN-20`. Xem [đánh giá](evaluation.md).
- [x] Có bản tối ưu 200 JD và 62 CV phục vụ thử nghiệm. Bộ CV chia 30 dev, 30 giữ riêng và 2 ca thiếu dữ liệu. [Data card](data-card.md) ghi nguồn và điều kiện sử dụng.
- [x] **A** đối chiếu bộ 320 JD và chuẩn bị danh mục 277 tin cho B chạy ngoại tuyến với 30 CV dev. Đã kiểm hợp đồng dữ liệu qua bộ nhúng giả lập. Mục đo Top 5 trên Ollama vẫn theo dõi riêng.
- [x] **A** chuẩn bị biến thể cùng 277 JD có thêm mô tả công việc để B đối chiếu trên dev. Mã, phiên bản, danh mục và mốc `as_of` của hai bản khớp nhau.
- [x] **A** nhập thử 5 JD mô phỏng qua API trên SQLite tạm. Cả 5 trả `201`, phiên bản 1, `pending_screening`, `published=false`. Đã kiểm gợi ý chỉ nhận phiên bản đã duyệt và còn hạn. Có mẫu JSON và danh mục thử nhỏ cho B. Xem [đánh giá](evaluation.md).
- [ ] **A** chuẩn hóa phần còn lại của danh mục và nối luồng chuyên viên duyệt theo phiên bản để thử qua web.
- [ ] **A + B** chạy giải thích bằng Qwen trên web. Lưu nguồn, kết quả khi thiếu căn cứ, cấu hình và ca lỗi Ollama.
- [ ] **B + C** chấm bổ sung 3 cặp mới của SV48, kiểm miền quét và đồng bộ danh mục 277 JD trước khi khóa ngưỡng. Chạy cùng cấu hình trên 30 CV giữ riêng để đo UR01/UR05. Bảng dev hiện có 49/150 tại 0,65, chưa có số đo nghiệm thu.
- [x] **A** kiểm `SV01`, `SV09` qua API cho TC-02. Cả hai trả `profile_incomplete` và đúng nhóm thông tin còn thiếu.
- [x] **A** kiểm Chrome cho `SV01`, `SV09`. Web báo đúng từng nhóm thiếu. Trên SQLite tạm, web chỉ hiện JD đã duyệt còn hạn, giữ hạng khi thiếu căn cứ và báo thử lại khi nhúng không sẵn sàng. Xem [đánh giá](evaluation.md).
- [x] **A** sửa mất khóa `null` của `education` khi chuyển hồ sơ sang B. Ca học tập hợp lệ trả 200; metadata sai vẫn trả 422. Có regression đọc lại lượt đã lưu.
- [x] **A** nhận bước kiểm ngữ nghĩa giải thích của B. Test giả lập kiểm chấp nhận, từ chối, schema sai và timeout; điểm và hạng giữ nguyên. Chưa tính là đã chạy Qwen thật trên web.
- [x] **A** cập nhật bảng dev 07–08/12 và hợp đồng chỉ số. 0,65 vẫn là ứng viên chưa khóa, chưa có số đo giữ riêng. Xem [đánh giá](evaluation.md).

### M7 — Hỏi đáp có nguồn

- [ ] **D + B** chạy 5 câu thử, gồm câu có đáp án kèm mục nguồn và câu ngoài phạm vi.
- [ ] **D** hoàn thiện tập dev và giữ riêng ít nhất 20 câu trả lời được cùng 10 câu ngoài phạm vi. **C + D** đối chiếu đáp án, mục nguồn và nhãn ngoài phạm vi. **B** đo dev và khóa ngưỡng từ chối.
- [ ] **D + B** chạy TC-26 trên tập giữ riêng, lưu `Recall@3`, câu trả lời, nguồn/trích dẫn, từ chối và các ca sai.

### M9 — Sàng lọc tin tuyển dụng

- [ ] **C** xác minh nhãn và nguồn. File tối ưu có 14 ca mô phỏng mang nhãn lừa đảo và 26 ca cùng nhãn được ghi là đã đối chiếu nguồn. Ca chỉ có dấu hiệu để trạng thái **Cần rà thêm** trong bảng rà soát.
- [ ] **B + C** chốt tập dev mô phỏng riêng, chi phí FN/FP và ngưỡng. Kiểm tra mã, thứ tự dòng, nhãn và nhật ký không đi vào dữ liệu chấm. **A + B** nối bộ chấm đúng mã/phiên bản và lưu trạng thái chuyển tiếp.
- [ ] **B + C** chạy TC-16 trên tập mô phỏng giữ riêng gồm 20 tin lừa đảo và 280 tin hợp lệ đã xác nhận nhãn. Mốc đạt là giữ đúng ít nhất 18/20, giữ nhầm tối đa 14/280. Lưu FN/FP và chi phí.

### Nghiệp vụ còn chờ theo SRS

- [ ] **A** hoàn thiện lưu nháp tin, duyệt hoặc xác nhận báo nhầm kèm lý do theo quyền chuyên viên, thay phiên bản đã duyệt và khôi phục đúng bản cuối đã lưu (TC-19–TC-21).
- [ ] **A + C** đối chiếu quyền thực thi theo OD-10. Demo hiện có sinh viên, reviewer và admin. SRS tách thêm quyền chuyên viên quan hệ doanh nghiệp và lãnh đạo.
- [ ] **A** tách nháp do agent tạo khỏi lượt gửi của sinh viên. Kiểm tra gửi lại sau khi mất phản hồi trả mã và thời điểm đơn gốc (TC-07, TC-10–TC-12).
- [ ] **A + C** làm luồng khảo sát theo đợt và kiểm thử chọn phản hồi hợp lệ mới nhất, mẫu số 0 và kết quả SQL tính tay (TC-22–TC-23).

## 2. Đối chiếu rubric

| Mục | Yêu cầu chính | Phụ trách | Bằng chứng cần chốt |
|---|---|---|---|
| **M1** | Ollama cục bộ, prompt bốn phần, nhiệt độ có lý do, lỗi/tắt an toàn | B, A | BGE-M3 chạy trên tin mẫu. Lưu lần chạy mô hình sinh và đối chiếu prompt, cấu hình, lỗi và phản hồi web. |
| **M2** | Web UI, `/docs`, ràng buộc SQLite, HTTP đúng, CORS theo danh sách | A | Có API và UI mẫu. Kiểm lại trên bản dự kiến phát hành, lưu màn hình và kết quả test. |
| **M3** | Ví dụ và ca biên trong spec, ít nhất 15 test trước code, thử nghiệm đồng thời hoặc metamorphic | A, C | 40 ca thu thập tại `186bd43` trước app. Lần chạy sau có ca 10 yêu cầu đồng thời tạo đúng một bản ghi. Rà [bằng chứng](evidence/test-first.md) và [đánh giá](evaluation.md) theo commit. |
| **M4** | GitHub chung, CI trên PR, bảo vệ `main`, PR dưới 200 dòng đủ 5 mục, `AGENTS.md` | A, B, C, D | Có workflow và cổng kích thước trong repo, có ghi nhận kiểm tra bảo vệ nhánh. Chốt PR của từng phần, trạng thái CI và quyền xem của giảng viên. |
| **M5** | Dữ liệu tái lập, bốn kiểm tra chất lượng, data card, hợp đồng chỉ số, đối chiếu SQL, biểu đồ từ 0 | A, C | Có seed mẫu 2 CV/2 JD. C xác nhận đối chiếu SQL; A/C ghi nguồn và cấu hình tái lập cho tập đánh giá. Xem [data card](data-card.md), [chỉ số](metrics.md). |
| **M6** | Hồ sơ quản trị và ROI theo mẫu, chi phí lỗi và điều kiện dừng | C | C rà [hồ sơ quản trị](ho_so_quan_tri.md), [ROI](roi.md) và xác nhận nguồn giả định, số đo thực. |
| **M7** | RAG có trích dẫn, đo ngưỡng từ chối, `Recall@k` trên ít nhất 20 câu vàng | B, D | Thực hiện checklist M7 ở mục 1, lưu báo cáo web và ca lỗi. |
| **M8** | Quyền theo hậu quả, xác nhận ghi trong code, tham số tối giản, log, ít nhất 10 tác vụ thử và 0 ghi trái phép trong tập chạy | A, B | Cổng và API đã có kiểm thử. Cần bằng chứng đầy đủ cho tập tác vụ thực tế và kết quả log tương ứng. |
| **M9** | Chọn ngưỡng theo chi phí lỗi trên dev, khóa trước khi đo bộ giữ riêng | B, C, A | Thực hiện checklist M9 ở mục 1, ghi cấu hình và số đo TC-16. |
| **M10** | Ngoài phạm vi mô-đun đã chọn. Video demo dự phòng vẫn thuộc hồ sơ bàn giao. | A, B, C, D | Kiểm mục 7 của bảng bàn giao dưới đây. |

## 3. Tám nhóm bàn giao

| Mục | Yêu cầu | Phụ trách | Trạng thái ngày 05/12 |
|---|---|---|---|
| **1. GitHub và đóng góp** | Repo chung, mời giảng viên, đóng góp thật từ cả nhóm, README chạy trên máy sạch trong tối đa 5 lệnh | A + cả nhóm | Có repo và README. Cần xác nhận quyền giảng viên, lịch sử đóng góp và lần chạy máy sạch. |
| **2. Phát hành và ZIP** | Tag `v1.0`, ZIP mã nguồn sạch, loại môi trường cục bộ, dữ liệu cá nhân, bí mật và thư mục phụ thuộc | A | Chờ bản đã được nhóm nghiệm thu. |
| **3. Dữ liệu và data card** | Script sinh kèm seed hoặc dữ liệu có nguồn/giấy phép phù hợp, dữ liệu đánh giá có phiên bản và nguồn | A, B, C, D | Có seed và bản dữ liệu thử. Cần chốt tập đánh giá và bộ mô phỏng TC-16 đủ quy mô. |
| **4. Tài liệu kỹ thuật** | SRS, đặc tả ví dụ/biên, kiến trúc, API, đánh giá, chỉ số và hướng dẫn chạy/sử dụng | C, A, B, D | Tài liệu nằm trong repo. Gắn bằng chứng kiểm thử theo phiên bản bàn giao. |
| **5. Quản trị và ROI** | Hồ sơ quản trị, ROI theo mẫu giảng viên, chi phí lỗi và tiêu chí dừng | C | Chờ C duyệt nội dung và số đo sử dụng. |
| **6. Hồ sơ nhóm và AI** | Cam kết nhóm, ít nhất 4 biên bản, 3 nhật ký tuần, đánh giá chéo nộp riêng, khai báo AI | C + cả nhóm | Theo dõi tại [hướng dẫn hồ sơ](team-records.md) và [khai báo AI](khai_bao_ai.md). Chỉ tính hồ sơ có bằng chứng thật. |
| **7. Video dự phòng** | Demo 3–5 phút, có phụ đề | C + cả nhóm | Chờ bản quay được cả nhóm duyệt. |
| **8. Bảo vệ đồ án** | Tối đa 10 slide, 10 câu hỏi dự kiến gắn bằng chứng, ai cũng giải thích được dự án | C + cả nhóm | Có danh sách câu hỏi dự kiến. Chờ slide và tập dượt. |

A và C đối chiếu hướng dẫn nộp chính thức, mã nhóm, thông tin giảng viên, hạn nộp và mẫu đính kèm khi tổng hợp bộ bàn giao.

## 4. Giao diện phần A — cập nhật 09/12/2026

- [x] A: nạp PDF hoặc dán CV, tự điền hồ sơ và tự gọi gợi ý khi đủ thông tin; phần sửa bốn trường gập mặc định.
- [x] A: sửa CV/thay PDF theo phiên bản; báo xung đột 409, giữ lựa chọn khi đổi CV và chặn phản hồi cũ sau đăng xuất.
- [x] A: danh mục tin thật đã duyệt/còn hạn, chi tiết đúng mã/phiên bản; giữ riêng luồng ứng tuyển thử có xác nhận.
- [x] A: duyệt desktop/mobile; 109 test và 27 kiểm tra trình duyệt đạt. Báo cáo: `D:/AI/outputs/CK08_Portal_redesign_2026-12-09/RESULT.md`.
- [x] A: tinh gọn Trang chủ 1/3 + 2/3, gom tải/sửa/thay PDF về `#ho-so`, sửa trích xuất mục dài có giới hạn nguyên văn + `qwen2.5:3b` (chỉ trích xuất CV), gỡ toàn bộ UI/dữ liệu mẫu mặc định (`--demo` opt-in), chạy bản sao DB sạch không dữ liệu mẫu (`111` test, `14` kiểm tra Chromium đạt; duyệt độc lập bởi Codex đang `REVIEW_PENDING`). Báo cáo: `D:/AI/outputs/CK08_Portal_profile_2026-12-09/RESULT.md`.
- [ ] A + B: chạy lại các luồng gợi ý/hỏi đáp với Ollama thật và ghi bằng chứng; kiểm tra giao diện dùng phản hồi mô phỏng chưa chứng minh chất lượng AI.
- [ ] C + B + D: hoàn tất các phép đo và tập giữ riêng theo checklist hiện hành; chưa đánh dấu đạt từ kết quả redesign.
