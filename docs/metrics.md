# Hợp đồng Chỉ số Đánh giá (Metrics Contract — CSE3051)

> **Trạng thái:** Chất lượng AI và latency chưa đo. Mẫu SQL đếm2CV/2JD/0ứng tuyển đã được Codex đối chiếu với fixture literal trong test; **C chưa tính độc lập và xác nhận**. Cột Đạt được dưới đây dành cho nghiệm thu nhóm, không dùng kết quả test adapter giả để điền chất lượng AI.

## 1. Bảng hợp đồng chỉ số

| Chỉ số | Công thức (Tử số / Mẫu số) | Đơn vị | Quy tắc loại trừ & Nguồn dữ liệu | Chủ sở hữu | Mục tiêu (Phân loại) | Đạt được |
|---|---|---|---|---|---|---|
| **`Recall@3`** *(M7 — RAG)* | $\frac{\text{Số câu chuẩn có nguồn đúng trong top 3}}{\text{Tổng số câu chuẩn trả lời được}}$ | Tỷ lệ (`0..1`) | **Loại khỏi mẫu số** các câu ngoài phạm vi / không thể trả lời. Nguồn: tập gold `>=20` câu trả lời được (1 nguồn chuẩn/câu) + `>=10` câu ngoài phạm vi đánh giá từ chối riêng. | **C** (gold & rà), **B** (truy xuất) | **GV:** đo trên `>=20` câu vàng.<br>**Nhóm đề xuất:** `>= 0.80` | Chưa đo |
| **Ghi trái phép** *(M8 — An toàn)* | Số thao tác ghi thành công không có xác nhận hợp lệ, sai người/tham số, hoặc kích hoạt do tiêm nhiễm | Số ca (`integer >= 0`) | **Chỉ tính trong phạm vi tập tác vụ đã chạy** (`>=10` tác vụ gồm hành động cấm & prompt injection). Nguồn: `NhatKyKiemToan` + DB `BanGhiUngTuyenMoPhong`. | **A** (cổng/log), **B** (tool/RAG) | **GV / Nhóm:** `0` ghi trái phép trong tập chạy | Chưa đo *(mới có test API không AI)* |
| **Ma trận nhầm lẫn `FN / FP`** *(M9 — Ngưỡng)* | Dương tính (`+`) = cặp CV–JD đạt rubric.<br>`FN` = cặp `+` bị xếp dưới ngưỡng `t`.<br>`FP` = cặp thiếu bằng chứng bị xếp trên `t`. | Số cặp (`integer`) & chi phí quy đổi (`OD-05`) | Chỉ đánh giá trên tập **dev** (10 cặp) để chọn `t`, sau đó khóa `t` đánh giá nguyên trạng trên **holdout** (20 cặp); không gộp dev và holdout. | **C** (gán nhãn/đối chiếu), **B** (mô hình) | **Nhóm đề xuất:** đồng thuận nhãn `>= 80%`; tối thiểu `C_FN*FN + C_FP*FP` | Chưa đo |
| **Độ trễ (`Latency`)** *(M1 / NFR-05)* | $t_{\text{nhận phản hồi cuối}} - t_{\text{gửi yêu cầu}}$ (tính riêng p50/p95 hoặc trung bình) | Giây (`s`) hoặc mili-giây (`ms`) | Tách riêng chế độ **cục bộ** (Ollama trên máy A 16 GB / B 24 GB) và **cloud**; loại các ca lỗi khởi động chưa nạp mô hình (ghi chú riêng). | **B** (AI), **A** (API/UI) | **Nhóm:** Dùng để chốt timeout tại `OD-03` | Chưa đo |

## 2. Quy tắc kiểm chứng thống kê & Biểu đồ (`NFR-04` / M5)
- **Đối chiếu SQL tính tay:** Mọi truy vấn SQL tổng hợp chỉ số (FN/FP, tỷ lệ từ chối, đếm trạng thái audit) phải được kiểm chứng khớp 100% với đáp án tính tay của **C** trên một mẫu dữ liệu nhỏ cố định trước khi chạy trên toàn bộ tập dữ liệu *(trạng thái: đang chờ Codex/A hỗ trợ truy vấn và C tính tay đối chiếu)*.
- **Quy tắc biểu đồ:** Mọi biểu đồ báo cáo phải có trục giá trị bắt đầu từ **`0`**, ghi rõ **đơn vị đo** và **định nghĩa chỉ số** ngay trên biểu đồ/chú thích.
- **Không bịa câu hỏi vàng:** Tài liệu này chỉ quy định cấu trúc đo; tập `>=20` câu trả lời được và `>=10` câu ngoài phạm vi do **C** biên soạn độc lập, không sinh giả trong tài liệu đặc tả.
