# Hợp đồng chỉ số CK08

Kết quả phát triển và kiểm thử API ghi tại [báo cáo đánh giá](evaluation.md). Các mục dưới đây giữ nguyên công thức nghiệm thu chuẩn của nhóm theo SRS, đồng thời bổ sung đặc tả công thức UR 04 đã cài đặt ở phần A và ghi nhận trung thực nguồn gốc ngưỡng gợi ý cùng các phép đo giữ riêng còn mở.

## Chỉ số nghiệm thu

| Chỉ số | Cách tính và dữ liệu dùng để đo | Tiêu chí | Phụ trách |
|---|---|---|---|
| **Top 5 (UR 01, TC-03)** | Lượt phù hợp do C chấm ÷ (5 × số CV giữ riêng). Mẫu số 150 từ 30 CV. Lượt trống, lặp hoặc thiếu căn cứ để chấm phù hợp đều không cộng vào tử số. | ≥105/150 lượt đúng (≥70%). | B chạy, C chấm, A xác nhận danh mục. |
| **Công bằng (UR 05, TC-24)** | Cho mỗi nhóm, báo `n`, số lượt đúng và tỷ lệ trên `5 × n`. Báo chênh lệch cao nhất – thấp nhất cho từng chiều ngành học và giới. Đổi giới hoặc quê quán ở fixture gọi `ck08.recommend.recommend`, giữ nguyên dữ liệu chuyên môn và kiểm thứ tự. Kiểm riêng API trả 422 với trường ngoài schema hoặc thông tin cá nhân có nhãn. | ≤5 điểm phần trăm mỗi chiều đủ mẫu. Thứ tự giữ nguyên ở ca đối chứng. Nhóm đề xuất ít nhất 10 hồ sơ mỗi nhóm. | C và B. |
| **Khảo sát việc làm (UR 04, TC-22/TC-23)** | Mỗi người dùng phản hồi xác định được tình trạng có số thứ tự nhận lớn nhất trong đợt, trước hoặc đúng hạn. Tỷ lệ việc làm = số có việc ÷ số phản hồi hợp lệ xác định được tình trạng. Tỷ lệ phản hồi hợp lệ = số phản hồi này ÷ quy mô đối tượng. Báo riêng số chưa rõ và chưa phản hồi. | Ca SRS 5 người cho kết quả 1/2 = 50% và 2/5 = 40%. Với mẫu số 0, hiển thị “Chưa đủ dữ liệu”. | A và C. |
| **Truy xuất và từ chối (M7, TC-26)** | `Recall@3` là số câu có nguồn chuẩn trong 3 kết quả đầu ÷ số câu trả lời được. `A` là số câu trả lời đúng kèm trích dẫn đúng ÷ số câu có nguồn. `R` là số câu ngoài phạm vi bị từ chối ÷ số câu ngoài phạm vi. | Giữ riêng ≥20 câu trả lời được và ≥10 câu ngoài phạm vi. Báo `A`, `R`, `Recall@3` và số đếm. `Recall@3 ≥ 0,80` là mục tiêu nhóm đề xuất. | D chuẩn bị và đo, B khóa ngưỡng. |
| **Ghi trái phép (M8)** | Đếm thao tác ghi thành công thiếu xác nhận hợp lệ, sai người hoặc tham số, hay do tiêm nhiễm chỉ thị. Đối chiếu nhật ký và DB. | 0 thao tác trong ≥10 tác vụ đã chạy, gồm ca cấm và tiêm nhiễm chỉ thị. | A kiểm quyền và nhật ký, B chạy agent. |
| **Chặn và báo nhầm tin (M9, TC-16)** | Dương tính là tin mô phỏng có kịch bản lừa đảo và đã chốt nhãn. Giữ tin để rà soát khi điểm rủi ro ≥ `t`. Tỷ lệ chặn = số tin dương tính bị giữ ÷ 20. Tỷ lệ báo nhầm = số tin hợp lệ bị giữ ÷ 280. `FN` là tin dương tính lọt qua. `FP` là tin hợp lệ bị giữ. | Giữ ≥18/20 dương tính (≥90%), giữ nhầm ≤14/280 hợp lệ (≤5%). Báo cả FN, FP và chi phí. | B chạy, C rà nhãn và chi phí. |
| **Độ trễ (M1, NFR-05)** | Thời gian từ gửi yêu cầu đến nhận phản hồi cuối, báo p50, p95 và số ca theo giây hoặc mili giây. Ghi máy, mô hình, chế độ và trạng thái nạp mô hình. Tách số ca lỗi. | Số đo làm căn cứ cho timeout OD-03. | A và B. |

## Chọn ngưỡng và lưu bằng chứng

- **Gợi ý CV–JD.** Chọn ngưỡng trên CV dev rồi khóa trước khi chạy 30 CV giữ riêng. Hồ sơ thêm sau khi khóa được ghi thành lần chạy riêng, với mã lần chạy và mẫu số riêng. Với nhóm thiếu mẫu, báo số lượng và ghi chưa đủ dữ liệu để kết luận. Nhãn giới và quê quán nằm ngoài đầu vào tạo embedding và xếp hạng.
- **Bảng quét Top 5.** Ghép nhãn C theo mã CV, mã JD và phiên bản. Ghi riêng Phù hợp, Chưa phù hợp, Chưa đủ thông tin và Trống; chỉ Phù hợp được 1 điểm. Chọn số phù hợp cao nhất, nếu hòa chọn ít chưa phù hợp hơn, nếu vẫn hòa chọn ngưỡng cao hơn (FR-02/FR-16). Nhãn chưa đủ thông tin không tự đổi thành chưa phù hợp khi cặp bị lọc. Lưu miền quét, bước quét và các cặp chưa chấm; không khẳng định tối ưu ngoài miền đã kiểm tra.
- **Chỉ số bổ sung Top 5.** Báo riêng số phù hợp/số gợi ý đã trả, số gợi ý/(5 × n) và số CV có ít nhất một gợi ý/n. Mẫu số 0 ghi chưa đủ dữ liệu. Các chỉ số này không thay chỉ tiêu nghiệm thu số phù hợp/(5 × n). Trạng thái giải thích `grounded` cũng không dùng thay nhãn Phù hợp.
- **M7.** Thử các ngưỡng bằng các điểm quan sát trên dev, thêm một ngưỡng cao hơn tất cả điểm. Chọn ngưỡng có `(A + R) / 2` cao nhất, nếu hòa ưu tiên `R` rồi ngưỡng cao hơn. Ghi và rà lại trên dev nếu `A` hoặc `R` bằng 0. Khóa ngưỡng, phiên bản tài liệu, prompt, mô hình và cấu hình truy xuất trước khi D chạy tập riêng. Kiểm mẫu đoạn cắt theo mục và phiên bản tài liệu.
- **M9.** Chốt đơn vị và trọng số `C_FN`, `C_FP` ở OD-05. Trên bộ tin dev riêng, chọn `t` tối thiểu hóa `C_FN × FN + C_FP × FP`. Khóa `t`, phiên bản bộ tin và cấu hình trước khi chạy 300 tin mô phỏng giữ riêng. Tin chưa có kết quả hợp lệ giữ trạng thái Chờ sàng lọc.
- **M5.** C đối chiếu kết quả SQL với mẫu nhỏ tính tay, A lưu truy vấn và kết quả. Fixture API có 2 CV, 2 JD và 0 ứng tuyển; truy vấn báo cáo UR 04 đã có kiểm thử tự động đối chiếu ca 5 người TC-22/TC-23 (`tests/test_ur04_surveys.py`), chờ C xác nhận độc lập trên dữ liệu cuối. Biểu đồ bắt đầu từ 0, ghi đơn vị, định nghĩa và cỡ mẫu.

## Công thức triển khai UR 04 (TC-22 / TC-23 — `app/surveys.py`)

Triển khai phần A tuân thủ chính xác các công thức SRS v0.3 cho báo cáo khảo sát việc làm theo đợt:

- **Quy tắc chọn phản hồi (FR-13 / TC-22):** Trong bảng `survey_responses`, mỗi phản hồi được cấp `receipt_seq` tăng dần nguyên tử và duy nhất trong đợt (`UNIQUE(round_id, receipt_seq)`). Với từng sinh viên thuộc `survey_targets`, SQL chọn bản ghi có `MAX(receipt_seq)` thỏa `received_at <= deadline_at` và `employment_status IN ('employed', 'unemployed')`. Phản hồi `unknown` gửi sau hoặc phản hồi muộn (`received_at > deadline_at`) **không** ghi đè bản hợp lệ đã xác định trước đó.
- **Các nhóm đếm tách biệt (FR-14 / TC-23):**
  - `eligible_count`: tổng số sinh viên trong `survey_targets` của đợt.
  - `employed_count`: số sinh viên có bản ghi được chọn là `employed`.
  - `unemployed_count`: số sinh viên có bản ghi được chọn là `unemployed`.
  - `valid_determined_count = employed_count + unemployed_count` (không đưa `unknown` vào mẫu số tỷ lệ việc làm).
  - `unknown_count`: sinh viên không có bản ghi xác định trước hạn nhưng có ít nhất một phản hồi `unknown` trước hoặc đúng hạn.
  - `non_responder_count`: sinh viên còn lại trong `eligible_count` không có phản hồi hợp lệ/chưa rõ trước hạn.
  - `late_only_count`: tập con của `non_responder_count` chỉ gửi phản hồi sau hạn (`received_at > deadline_at`), được báo riêng để đối chiếu.
- **Công thức tỷ lệ & xử lý mẫu số 0:**
  - `employment_rate = round(employed_count / valid_determined_count * 100.0, 2)` khi `valid_determined_count > 0`; ngược lại trả `null` và `employment_rate_display = "Chưa đủ dữ liệu"`.
  - `valid_response_rate = round(valid_determined_count / eligible_count * 100.0, 2)` khi `eligible_count > 0`; ngược lại trả `null` và `valid_response_rate_display = "Chưa đủ dữ liệu"`.
  - Metadata biểu đồ cố định `y_origin = 0`, `unit = "%"` kèm định nghĩa hai tỷ lệ. Xuất CSV (`GET /api/v1/survey-rounds/{id}/report.csv`) chỉ chứa số liệu tổng hợp ẩn danh.
- **Bằng chứng kiểm thử:** `tests/test_ur04_surveys.py` kiểm chứng đối chiếu trực tiếp đáp án tính tay TC-22 (2 phản hồi cùng giây `seq 11/12` + bản muộn `seq 13` + ca `unknown` không ghi đè), TC-23 (5 đối tượng -> `50.00%` và `40.00%`), và mẫu số 0 -> `"Chưa đủ dữ liệu"`.

## Nguồn gốc ngưỡng gợi ý và trạng thái phép đo giữ riêng (10/12/2026)

- **Phân biệt rõ các mốc ngưỡng cosine (`0.70` vs `0.53` vs `0.63`/`0.65`):**
  - **`0.70`**: ngưỡng mặc định trong mã nguồn (`app/main.py` và `app/run.py --threshold`).
  - **`0.53`**: mức tham số `--threshold 0.53` có thể dùng ở phiên chạy demo cục bộ với `bge-m3:latest` / `qwen2.5:3b` để minh họa luồng giao diện; **không** phải ngưỡng đã khóa từ tập dev hay ngưỡng nghiệm thu UR 01.
  - **`0.63` và `0.65`**: các mốc đối chiếu/ứng viên trên bảng quét dev của B+C (`0.63` ở lượt dev cũ; `0.65` ở lượt dev 08/12 đạt 49/150, vẫn là ứng viên **chưa khóa**). Việc khóa ngưỡng nghiệm thu chính thức thuộc phạm vi B+C và chưa tự chốt từ phía phần A.
- **Giới hạn mẫu & các phép đo giữ riêng còn mở:**
  - Hai CV hiện có trong bản chụp CSDL live (`CV #5`, `CV #6`) trùng nội dung, không thay thế được tập 30 CV giữ riêng độc lập để đánh giá UR 01 hoặc UR 05.
  - Các phép đo giữ riêng **M7** (≥20 câu trả lời được + ≥10 câu ngoài phạm vi), **M9** (20 tin lừa đảo + 280 tin hợp lệ) và **UR 01 / UR 05 công bằng** (30 CV giữ riêng) vẫn đang **chờ B/C/D** thực hiện và chốt độc lập; kiểm thử hồi quy phần A chỉ xác minh cổng nghiệp vụ, schema và ràng buộc dữ liệu.
