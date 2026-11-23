# Thẻ Dữ liệu (Data Card — CSE3051)

> **Trạng thái:** **BẢN NHÁP (`Draft`)** mô tả kế hoạch dữ liệu tổng hợp theo `docs/srs.md` (`DR-02`, `PR-03`). **Chưa** có tập dữ liệu được **C** phê duyệt và **chưa** có dữ liệu vàng hoàn chỉnh.

## 1. Phân tách hiện trạng vs Kế hoạch

| Hạng mục | Hiện trạng tại snapshot (`23/11/2026`) | Kế hoạch đề xuất trong SRS (Chưa đạt) |
|---|---|---|
| **Dữ liệu kiểm thử API** | Đã có fixture mức smoke `2 CV / 2 JD` tại app/seed.py, seed3051. **Không đủ** cho quy mô đề xuất của SRS. | `8 JD`, `20 CV` tổng hợp, `4–6` tài liệu nguồn RAG có cấu trúc. |
| **Tập dev & holdout CV–JD** | Chưa có dữ liệu gán nhãn. | `10` cặp dev + `20` cặp holdout (kiểm tra tránh rò rỉ gần trùng). |
| **Tập RAG (M7)** | Chưa có câu hỏi vàng. | `20` câu dev; holdout tách riêng `>=20` câu trả lời được (1 nguồn chuẩn/câu) + `>=10` câu ngoài phạm vi. |
| **Seed & Script kiểm tra** | app/seed.py và app/data_quality.py chạy được; test cố ý gây4nhóm lỗi và kiểm phát hiện. Khóa tài khoản ngẫu nhiên tách khỏi dữ liệu seed. | **C** kiểm tra độc lập, gán nhãn và chốt `data card` chính thức. |

## 2. Nguồn gốc, Quyền phân phối & Giới hạn an toàn
- **Chỉ dữ liệu tổng hợp hoặc công khai có giấy phép phù hợp:** Toàn bộ CV, JD và văn bản quy chế mô phỏng do nhóm tự biên soạn/tổng hợp có kiểm soát. Không trích dẫn hoặc tuyên bố sử dụng bộ dữ liệu ngoài hay giấy phép bên thứ ba nào chưa được kiểm chứng.
- **Không được phân phối trong repo/ZIP:**
  - Tài liệu/đề bài gốc nội bộ của giảng viên (nếu có hạn chế phân phối).
  - CV thật, thông tin cá nhân thật (PII).
  - Khóa API, tệp `.env`, mật khẩu hay dữ liệu trong `var/`.
- **Mục đích sử dụng:** Chỉ phục vụ phát triển, kiểm thử tự động, đánh giá M7–M9 và demo học thuật CSE3051; không dùng huấn luyện mô hình ngoài phạm vi ngưỡng M9.

## 3. Bốn kiểm tra chất lượng dữ liệu bắt buộc (`DR-02` / M5)
Script seed/kiểm tra dữ liệu (do **A** cài đặt cơ chế, **C** đối chiếu) phải phát hiện và chặn 4 nhóm lỗi:
1. **Thiếu trường bắt buộc:** Văn bản rỗng, thiếu mã định danh, thiếu chủ sở hữu hoặc thiếu nhãn ở tập đã gán nhãn.
2. **Trùng lặp:** Trùng cặp chủ sở hữu–CV–JD hoặc gần trùng gây rò rỉ giữa dev và holdout.
3. **Ngoài miền giá trị:** Độ dài vượt ngưỡng (`OD-01`), vai trò không hợp lệ, định dạng PDF không có lớp chữ.
4. **Lỗi tham chiếu / nhất quán:** `FK` trỏ tới CV/JD/tài liệu RAG không tồn tại hoặc mã phiên bản/mục không khớp.

## 4. Lưu giữ & Trách nhiệm (`OD-04`)
- Thời hạn lưu giữ, quy trình xóa và người chịu trách nhiệm cuối cùng cho tập dữ liệu đang chờ **C** và **A** chốt tại `OD-04` trong `docs/ho_so_quan_tri.md`.
