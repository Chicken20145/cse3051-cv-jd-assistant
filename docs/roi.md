# ROI và chi phí lỗi của CK08

Bản ngày 05/12/2026 để **C** chốt cùng **A** và **B**. Đơn vị, trọng số, số lần chạy và ROI thực tế đang chờ số đo. Tài liệu đưa công thức để nhóm áp dụng cho cùng một kỳ và cùng khối lượng công việc.

## 1. Tính chi phí sàng lọc tin M9

Dương tính là **tin lừa đảo theo nhãn chuẩn của tập mô phỏng**. Bộ chấm đề nghị giữ tin để rà khi điểm rủi ro `>= t`. Người có quyền quyết định việc duyệt tin.

| Kết quả | Cách đếm |
|---|---|
| **TP** | Tin lừa đảo được giữ để rà |
| **FN** | Tin lừa đảo lọt qua bước sàng lọc |
| **FP** | Tin hợp lệ bị giữ nhầm để rà |
| **TN** | Tin hợp lệ qua bước sàng lọc |

**C** chốt trước đơn vị và chi phí mỗi FN/FP. Có thể dùng phút công quy đổi nếu nhóm giải thích được cả chi phí bỏ sót và công rà nhầm trong cùng đơn vị. **B** chạy trên tập dev mô phỏng và chọn ngưỡng làm thấp nhất `C_FN × FN(t) + C_FP × FP(t)`, ghi cách chọn và khóa cấu hình trước khi mở tập giữ riêng. Trường hợp điểm bằng ngưỡng được giữ để rà.

Tập **TC-16** gồm 20 tin lừa đảo mô phỏng và 280 tin hợp lệ đã xác nhận nhãn. Ghi toàn bộ TP, FN, FP, TN và tổng chi phí lỗi. Mốc đạt là giữ đúng ít nhất **18 trong 20** tin lừa đảo và giữ nhầm tối đa **14 trong 280** tin hợp lệ. Các tin chỉ có dấu hiệu nghi vấn cần được C rà căn cứ trước khi đưa vào nhãn chuẩn. Thang điểm trên áp dụng cho rủi ro JD. Top 5 và M7 có cách tính riêng tại [hợp đồng chỉ số](metrics.md).

## 2. Tính lợi ích ròng và ROI

| Khoản cân đo | Cách lấy số |
|---|---|
| Chi phí đối chứng | Dùng cách làm thủ công trên quy mô tương đương. Ghi thời gian, công rà và chi phí lỗi theo cùng định nghĩa FP/FN. |
| Chi phí giải pháp | Ghi chi phí triển khai, vận hành, rà thủ công còn lại và lỗi FN/FP. Tính mỗi khoản một lần. |
| Lợi ích ròng | Chi phí đối chứng trừ chi phí giải pháp. |
| ROI | Lợi ích ròng chia cho tổng chi phí triển khai và vận hành đã công bố, với mẫu số dương. |

C lưu bảng tính, số mẫu, đơn vị và nguồn cho từng khoản. A và B ghi cấu hình máy, phiên bản mô hình và độ trễ. Nếu thiếu số đo để tính, để trạng thái **chờ đo**. D và B cung cấp kết quả M7 cho quyết định vận hành.

## 3. Điều kiện dừng và rà lại

- **M9** chưa đạt một trong hai mốc TC-16 hoặc chi phí kiểm thử chưa thể đối chiếu. Giữ rà tay và kiểm tra trường hợp bỏ sót, giữ nhầm.
- **Hiệu quả** lợi ích ròng không dương theo cùng kỳ và quy mô đối chứng. Xem lại thời gian rà tay, chi phí vận hành và trọng số lỗi.
- **An toàn** có ghi trái phép hoặc lộ khóa/dữ liệu. Áp dụng [quy trình sự cố](ho_so_quan_tri.md).
- **Chất lượng** M7, từ chối hoặc độ trễ không đạt mốc nhóm đã khóa. Dùng kết quả của D và B để xác định phần còn thiếu trước khi thử lại.

Ghi rõ người quyết định, lý do và bằng chứng cho mỗi lần chạy tại [đánh giá](evaluation.md).
