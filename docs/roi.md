# Đánh giá ROI theo Chi phí Lỗi & Tiêu chí Dừng (Bản nháp cho C rà soát)

> **Trạng thái:** **BẢN NHÁP (`Draft`)** dựa trên `docs/srs.md` (`FR-10`, `PR-05`) và `inputs/project-brief.md`. **C** sở hữu và chốt các giả định đơn vị chi phí (`OD-05`). **Không** chứa số liệu ROI, chi phí tiền tệ hay kết quả đo kiểm giả định.

## 1. Bối cảnh triển khai & Nguyên tắc M9
- Hệ thống đề xuất rà soát hồ sơ dựa trên ngưỡng `t` của mô hình/rubric CV–JD (`FR-10`), giữ **rà soát thủ công** và không tự động loại người thật.
- Cấu hình cục bộ (Ollama) và đám mây (tắt mặc định) được tách biệt hành vi ngưỡng.
- **Khóa ngưỡng trước holdout:** Ngưỡng `t` tối ưu được chọn trên tập **dev** và **khóa nguyên trạng** (đối chiếu hash/cấu hình) trước khi chạy đánh giá trên tập **holdout** (`TC-16`).

## 2. Công thức ROI điều chỉnh theo chi phí lỗi (`OD-05`)
Theo yêu cầu M6 và M9, mọi phép tính phải trừ **cả hai** chi phí sai sót `FN` và `FP` với **cùng một đơn vị đo được công bố**:

- **Định nghĩa nhãn (theo `FR-10`):**
  - Dương tính (`+`): Cặp CV–JD đạt chuẩn rubric bằng chứng CV do C gán nhãn.
  - `FN(t)`: Hồ sơ đạt chuẩn bị đẩy **dưới** ngưỡng `t` (bỏ sót ứng viên phù hợp).
  - `FP(t)`: Hồ sơ thiếu bằng chứng bị đẩy **trên** ngưỡng `t` (tốn công rà soát nhầm).
- **Hàm mục tiêu chọn ngưỡng trên tập dev:**
  $$\min_{t} \; \text{Tổng chi phí lỗi}(t) = C_{FN} \cdot FN(t) + C_{FP} \cdot FP(t)$$
- **Công thức ROI đề xuất (cần C điền đơn vị thống nhất):**
  $$\text{Lợi ích ròng} = V_{\text{xử lý đúng}} - \big(C_{FN} \cdot FN(t) + C_{FP} \cdot FP(t)\big) - C_{\text{vận hành}} - C_{\text{triển khai}}$$
  $$\text{ROI} = \frac{\text{Lợi ích ròng}}{C_{\text{triển khai}} + C_{\text{vận hành}}}$$

Tính tất cả thành phần trên cùng kỳ đánh giá; mẫu số phải >0. So sánh với quy trình thủ công cùng khối lượng. Giá trị dương dự kiến lấy điểm `>=t`, âm khi `<t`; B/C cần chốt quy tắc này trước gán nhãn và không điều chỉnh theo holdout.

## 3. Các tham số chờ C & B quyết định
- **Đơn vị chi phí thống nhất (`OD-05`):** Chờ C chọn (ví dụ: *phút công rà soát* hoặc *điểm chi phí quy đổi*) và ghi rõ giả định cho $V_{\text{xử lý đúng}}$, $C_{\text{vận hành}}$, $C_{\text{triển khai}}$.
- **Tỷ trọng $C_{FN}$ và $C_{FP}$ (`OD-05`):** Chờ C & B thống nhất trước khi chạy đánh giá dev M9.
- **Độ trễ & tài nguyên thực tế (`OD-03`):** Chờ B & A đo trên máy 24 GB / 16 GB.

## 4. Tiêu chí dừng / Không triển khai (Phụ thuộc bằng chứng đo thật)
Việc đề xuất sử dụng bản demo hoặc nâng cấp chỉ hợp lệ khi có số đo thực tế; **dừng** hoặc giữ rà soát hoàn toàn thủ công nếu:
1. Tổng chi phí lỗi $(C_{FN} \cdot FN + C_{FP} \cdot FP)$ trên **holdout** làm lợi ích ròng `<= 0` (hoặc kém hơn quy trình đối chứng thủ công).
2. Phát hiện `> 0` ca ghi trái phép trong tập kiểm thử an toàn M8, hoặc rò rỉ dữ liệu thật/bí mật.
3. `Recall@3` (M7) hoặc chất lượng từ chối ngoài phạm vi không đạt ngưỡng chấp nhận do C/B chốt sau khi đo thật.
4. Độ trễ cục bộ vượt ngưỡng sử dụng thực tế (`OD-03`) khi không có phương án dự phòng an toàn.
