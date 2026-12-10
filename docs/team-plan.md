# Kế hoạch triển khai CK08

Cập nhật ngày 05/12/2026 cho nhóm A–B–C–D. [SRS v0.2](srs.md) là căn cứ chốt yêu cầu. [Checklist bàn giao](teacher-checklist.md) dùng để đánh dấu theo bằng chứng. Các mốc dưới đây theo thứ tự công việc. C đối chiếu hạn nộp và biểu mẫu với giảng viên trước khi ghi ngày chính thức.

## 1. Phân công

| Vai | Phụ trách | Đầu ra cần bàn giao |
|---|---|---|
| **A** (16 GB RAM) | Web, FastAPI, SQLite, quyền truy cập, cổng xác nhận ghi một lần, phiên bản JD, Git/CI và phát hành | Hợp đồng API, nhật ký nhập JD, bằng chứng kiểm thử, bản chạy máy sạch, tag và ZIP |
| **B** (24 GB RAM) | Ollama, xếp hạng bằng BGE-M3, giải thích bằng Qwen, RAG và bộ chấm M9 | Cấu hình tái lập, ngưỡng đã khóa, kết quả dev/holdout, kiểm thử tích hợp |
| **C** | SRS, dữ liệu JD/CV, nhãn gợi ý và M9, đối chiếu chỉ số, quản trị, ROI và hồ sơ nhóm | Bản dữ liệu có nguồn, bảng chấm, kết quả đối chiếu, hồ sơ bàn giao |
| **D** (từ 04/12/2026) | Bộ câu hỏi, kiểm thử và minh chứng M7 trên web | Câu hỏi có đáp án và nguồn, ca ngoài phạm vi, kết quả truy xuất, trích dẫn và từ chối |

## 2. Tình trạng ngày 05/12/2026

- A đã nối web và API gợi ý với BGE-M3 trên dữ liệu mẫu, có luồng nộp phiên bản JD và kiểm tra phản hồi của bộ chấm. Điểm mặc định trên web hiện là `0,70`. Khi chưa bật bộ chấm, phiên bản mới bắt đầu ở `pending_screening`. Web gợi ý từ các phiên bản đã duyệt và còn hạn.
- Bộ làm việc có 320 JD và 62 CV. Danh mục dev rút từ bộ tin có 277 JD, kèm biến thể cùng danh mục chỉ thêm mô tả công việc để B thử. CV gồm 30 dev, 30 giữ riêng cho UR01/UR05 và hai ca TC-02 `SV01`, `SV09`. Mốc 150 CV mô phỏng là quy mô toàn đồ án. Xem [data card](data-card.md).
- Vòng thử cũ dùng 10 CV × 20 JD ở ngưỡng `0,63`. Lọc điều kiện bắt buộc giảm số gợi ý lệch từ 16 xuống 13. Số gợi ý đúng vẫn là 3 và kết quả theo cách tính UR01 vẫn là 3/50 ở cả hai lượt. Xem [đánh giá](evaluation.md).
- Tập mô phỏng TC-16, ngưỡng chính thức của M7/M9 và kết quả trên các tập nghiệm thu vẫn chờ xác nhận. Xem [hợp đồng chỉ số](metrics.md) và [checklist](teacher-checklist.md).

## 3. Thứ tự thực hiện

### Việc của từng người ở lượt tới

| Vai | Làm ngay | Bàn giao |
|---|---|---|
| **A** | Đã sửa lỗi metadata học tập `null` và nhận bước kiểm chứng giải thích của B ngày 09/12. Giữ hai bản cùng 277 tin đã bàn giao. Khi nhận ngưỡng B đã khóa, đưa cấu hình vào web thử và đo lại luồng chính, gồm độ trễ. M7 còn cần tích hợp adapter theo đúng mục nguồn. | Mã sửa, test hồi quy, [báo cáo đo](evaluation.md) và checklist. Ngưỡng web hiện vẫn là 0,70, chưa thay bằng ứng viên dev. |
| **B** | Đối chiếu kết quả 30 CV dev × 280 tin với danh mục 277 JD của A. Phân tích các cặp lệch và thiếu thông tin, kiểm miền quét ngưỡng, ghép nhãn C bổ sung rồi khóa cấu hình. 0,65 mới là ứng viên, giữ 49/150 như 0,63. Hỗ trợ D chạy M7 và chuẩn bị M9 tiếng Việt. | Gửi **C** các cặp mới cần chấm. Gửi **A** ngưỡng, mã băm danh mục/model và cấu hình đã khóa. Sau đó mới đo 30 CV giữ riêng, báo Top 5 và công bằng. |
| **C** | Đã trả nhãn dev. Chấm 3 cặp SV48 trong phiếu mới của B, rà căn cứ còn thiếu ở cặp bị lọc khi tăng 0,63 lên 0,65. Giữ riêng 30 CV nghiệm thu; không tự suy diễn dữ liệu để đổi nhãn. Tiếp tục rà nhãn M9, giữ **Cần rà thêm** khi bằng chứng chưa đủ. | Trả **B** nhãn cùng căn cứ và trường chưa xác minh. Tách nhãn M9 khỏi nhãn phù hợp CV–JD. Chỉ mở tập giữ riêng sau khi cấu hình đã khóa. |
| **D** | Soạn **5 câu thử M7**, gợi ý 3 câu có đáp án và 2 câu ngoài phạm vi. Với câu có đáp án, ghi đáp án kỳ vọng, tên tài liệu, mục và đoạn nguồn. Chạy thử cùng B, ghi web trả lời, trích dẫn và từ chối ra sao. | Gửi **B** bảng 5 câu và lỗi cần sửa. Sau pilot, chuẩn bị tập dev và tập giữ riêng gồm ít nhất 20 câu trả lời được, 10 câu ngoài phạm vi. |

A thử nhập và B có thể bắt đầu song song nếu đã có danh mục mô phỏng thống nhất. B gửi kết quả cho C chấm trước khi khóa ngưỡng Top 5. D chuẩn bị câu hỏi M7 trong lúc đó. Ba ngưỡng của Top 5, M7 và M9 được chọn trên tập dev riêng của từng luồng.

### Các mốc đến khi bàn giao

| Mốc | Ai làm và đầu vào | Điều kiện hoàn thành |
|---|---|---|
| **1. Nhập thử JD** | **A** dùng [API](api.md) để chuyển một nhóm JD mẫu sang JSON. Đối chiếu trường lương, phụ cấp, kinh nghiệm, phí, hạn có múi giờ và mã nguồn. Giữ thông tin nhãn và nhật ký sửa ngoài văn bản đầu vào. | Payload hợp lệ, ghi lại lỗi từng dòng, kiểm được trạng thái khi chưa bật sàng lọc và đường đi của tin được duyệt trong môi trường thử. Chốt danh mục cho B chạy. |
| **2. Chọn ngưỡng Top 5** | **B** chạy trên 30 CV dev với danh mục và phiên bản JD đã chốt. **C** chấm kết quả. Dùng `0,63` làm điểm so sánh với bộ cũ, lưu `0,70` là mặc định hiện tại để dễ đối chiếu. | Lưu nhãn, điểm, hạng, trạng thái giải thích, phiên bản dữ liệu/model, cách chọn ngưỡng và ngưỡng đã khóa. **A** đưa cấu hình đã khóa vào bản kiểm thử web. |
| **3. Đo UR01/UR05** | **B + C** chỉ mở tập 30 CV giữ riêng sau khi khóa cấu hình. **A** chạy hai ca thiếu dữ liệu qua web/API riêng. | Báo cáo số đúng trên 150 vị trí Top 5, chênh lệch theo ngành/giới, kết quả đổi trường nhân khẩu học với thông tin chuyên môn giữ nguyên, lỗi và bằng chứng. Mốc UR01 là ít nhất 105/150, UR05 tối đa 5 điểm phần trăm theo từng chiều đủ mẫu. |
| **4. Thử và nghiệm thu M7** | **D** chọn tài liệu quy chế/thực tập có nguồn và soạn 5 câu thử gồm câu trả lời được và câu ngoài phạm vi. **B + D** chạy pilot. **C + D** đối chiếu đáp án, mục nguồn và nhãn ngoài phạm vi. **D** lập tập dev và giữ riêng ít nhất 20 câu trả lời được cùng 10 câu ngoài phạm vi. | **B** khóa ngưỡng từ chối trên dev. **D + B** chạy TC-26 và lưu `Recall@3`, câu trả lời, trích dẫn, từ chối, cấu hình và ca lỗi. |
| **5. Thử và nghiệm thu M9** | **C** rà căn cứ nhãn, đánh dấu ca mô phỏng và khóa dữ liệu dev/holdout riêng. **B** chọn ngưỡng theo chi phí FN/FP trên dev. **A** nối bộ chấm đúng mã và phiên bản JD trong môi trường thử. | TC-16 có 20 tin lừa đảo mô phỏng và 280 tin hợp lệ đã xác nhận nhãn trong tập nghiệm thu mô phỏng. Kết quả ghi số giữ đúng, số giữ nhầm, FN/FP và chi phí. SRS yêu cầu giữ đúng ít nhất 18/20, giữ nhầm tối đa 14/280. |
| **6. Hoàn thiện UR 02, UR 03, UR 04** | **A** nối duyệt phiên bản JD với quyền chuyên viên, kiểm phục hồi. **A** tách nháp agent và gửi hồ sơ của sinh viên. **A + C** làm luồng khảo sát, phản hồi và báo cáo theo đợt. | Kiểm TC-19–TC-23 và TC-07, TC-10–TC-12. Có bằng chứng giữ bản tin đã duyệt đang còn hạn, trả mã đơn gốc khi thử lại và tính đúng mẫu số khảo sát. |
| **7. Hoàn tất kiểm thử và nộp bài** | **A + B** rà bằng chứng M1/M2/M3/M8 và đường chạy lỗi. **A + C** đối chiếu SQL/chỉ số và dữ liệu. **C + D** rà bằng chứng, soạn nội dung demo/bảo vệ; cả nhóm chạy lại bản phát hành dự kiến. | PR dưới 200 dòng thêm/xóa, CI xanh và một người duyệt. Kiểm tra [8 nhóm bàn giao](teacher-checklist.md), xác nhận hiện vật trước khi gắn tag `v1.0` và xuất ZIP. |

Mốc 1–2 có thể tiến hành song song ở môi trường thử nếu B có danh mục mô phỏng đã khóa. D làm M7 và C rà M9 ngay trong lúc A và B thử luồng gợi ý. Các ngưỡng đã khóa cần gắn với bộ dữ liệu và phiên bản đánh giá.

## 4. Hồ sơ và chứng cứ

- Khung 3 tuần ban đầu dùng ngày tương đối. Nhóm dùng phân công bốn người và thứ tự công việc ở mục 3 để điều phối hiện tại.
- Giữ [bằng chứng test-first](evidence/test-first.md) và mốc `186bd43` cho phần API. Mỗi lượt thử ghi nhánh/commit, tập dữ liệu, cấu hình, lệnh và kết quả.
- C thu biên bản và nhật ký thật theo [hướng dẫn hồ sơ nhóm](team-records.md). A, B và D cung cấp minh chứng cho phần mình phụ trách.
