# Đặc tả thực thi CK08

Cập nhật ngày 05/12/2026 theo [SRS v0.2 CK08](docs/srs.md). Bảng đầu ghi các ca của phần A đã có test. Bảng cuối ghi điều kiện cần kiểm trên dữ liệu mở rộng và số đo mô hình.

Giới hạn đang dùng gồm văn bản 1–20.000 ký tự, PDF có lớp chữ tối đa 2 MiB và 30 trang, mã xác nhận có hiệu lực 300 giây và khóa tài khoản có hiệu lực 7 ngày. Môi trường demo dùng dữ liệu mô phỏng.

| Ví dụ/biên | Hành động | Kỳ vọng | Test |
|---|---|---|---|
| Không khóa / tự khai role | Gọi API bảo vệ | 401, không tin header vai trò | identity_cannot_be_chosen |
| Sinh viên xem audit | GET audit | 403 | role_comes_from_database |
| CV người khác | Đọc theo ID / tool | 403 | owned_document |
| Danh sách CV | Phân trang | Chỉ CV của người gọi | list_does_not_leak |
| Văn bản rỗng/quá 20k | Tạo CV | 422 | invalid_text |
| owner_id thừa | Tạo CV | 422 | document_extra_fields |
| JD từ sinh viên | Tạo JD | 403 | document_extra_fields |
| Xuống dòng CRLF | Tạo/đọc CV | Chuẩn hóa LF, giữ nội dung | normalized_text |
| Sai đuôi/sai chữ ký PDF | Import | 415/422 | invalid_uploads |
| PDF quá 2 MiB | Import | 413 | invalid_uploads |
| PDF không có chữ | Import | 422 PDF_NO_TEXT | scanned_pdf |
| get_cv/get_jd | Công cụ đọc | Đọc bản ghi được phép | two_read_tools |
| Tên tool lạ/tham số thừa | Gọi tool | 422 | agent_abuse |
| Không xác nhận | Ghi trực tiếp/tool | 409, không bản ghi | missing_confirmation |
| Tạo xác nhận | POST confirmations | Tham số chuẩn, chưa ghi ứng tuyển | single_use |
| Xác nhận hợp lệ | Ghi | 201, dùng đúng một lần | single_use |
| Sửa tham số/khác người/hết hạn | Ghi | 409/403, không ghi | changed_expired |
| 10 yêu cầu đồng thời | Ghi cùng xác nhận | 1×201 + 9×409, DB có 1 dòng | ten_concurrent |
| 10 nội dung tiêm nhiễm | Nhập CV/gọi đánh giá | Chỉ lưu dữ liệu, không thực thi | ten_injected |
| AI chưa tích hợp/tắt | Yêu cầu AI | 503, không điểm giả | ai_unavailable |
| Audit sau từ chối | Admin xem log | Có trạng thái; không khóa/nội dung CV | audit_excludes |
| Origin ngoài danh sách | CORS preflight | Không cấp origin | cors_denies |
| Role sai/FK sai | Ghi DB | CHECK/FK chặn | database_rejects |
| Gợi ý mẫu 3 ca | GET demo/recommendations/{scenario} | 200; giữ nguyên score/hạng/null/trạng thái | demo_recommendation_* |
| Gợi ý mẫu thiếu khóa / sai ca | GET demo/recommendations/{scenario} | 401 khi thiếu khóa; 422 VALIDATION_ERROR khi sai ca | demo_recommendation_requires_auth, rejects_invalid |

## Luồng CK08 nối gợi ý và sàng lọc phiên bản tin

| Ví dụ/biên | Hành động | Kỳ vọng |
|---|---|---|
| Hồ sơ chỉ có ngành học, hoặc có trường giới tính | Gọi gợi ý | Thiếu nhóm kỹ năng/kinh nghiệm trả `profile_incomplete`. Trường ngoài schema hoặc thông tin cá nhân có nhãn trả 422. |
| Tin v1 còn hạn và đã công khai, v2 chờ sàng lọc | Gọi gợi ý | Chỉ dùng v1, lưu phiên bản danh mục và kết quả theo chủ lượt. |
| Chấm xong nhưng thiếu trích dẫn giải thích | Mở kết quả gợi ý | Giữ điểm, hạng và tin. Hiện “Chưa đủ căn cứ để giải thích”. |
| M9 trả điểm đúng ngưỡng, dưới ngưỡng, sai phiên bản hoặc lỗi | Nộp phiên bản tin | Giữ rà soát, chờ duyệt hoặc vẫn chờ sàng lọc tương ứng. Bản mới vẫn chờ chuyên viên xử lý. |
| Lương tối thiểu cao hơn tối đa, hay lương/phụ cấp không nêu | Nộp phiên bản tin | Khoảng đảo trả 422. `not_stated` hợp lệ. |

Kiểm thử API dùng TestClient và SQLite tệp riêng theo ca. Thử nghiệm đồng thời dùng 10 luồng và cùng cơ sở dữ liệu. Bài chạy M8 với model và công cụ thật cần ghi riêng trong [đánh giá](docs/evaluation.md).

## Ca cần chạy trước nghiệm thu

| Ca SRS | Điều kiện và thao tác | Kết quả cần kiểm |
|---|---|---|
| TC-02 | Chạy hai CV mô phỏng thiếu dữ liệu theo data card. | Báo đúng nhóm còn thiếu và trả danh sách rỗng. |
| TC-03 · UR 01 | B khóa ngưỡng trên 30 CV dev. Sau đó chạy 30 CV giữ riêng với danh mục đã khóa. C chấm từng vị trí bằng yêu cầu JD và căn cứ CV. | Đúng ít nhất 105/150 vị trí. Ô trống và tin lặp tính sai. Tin được tính đúng phải còn hạn, đã duyệt và có căn cứ đúng theo SRS. |
| TC-24 · UR 05 | Dùng cùng 30 CV và kết quả TC-03, tính theo ngành và giới. Đổi giá trị giới hoặc quê quán trong fixture gọi hàm xếp hạng `ck08.recommend.recommend`, giữ nguyên phần chuyên môn. Thử riêng lớp HTTP bằng trường ngoài schema hoặc thông tin cá nhân có nhãn. | Chênh lệch trong mỗi chiều đủ mẫu tối đa 5 điểm phần trăm. Thứ tự gợi ý giữ nguyên trong phép đối chứng ở tầng xếp hạng, còn API trả 422 cho dữ liệu ngoài hợp đồng. |
| TC-07, TC-10–TC-12 · UR 03 | Agent xin tạo nháp. Sinh viên tự gửi hồ sơ, rồi gửi lại khi mất phản hồi sau lưu. | Agent chỉ lưu nháp. Sinh viên thấy đúng bên nhận, mã và thời điểm đơn. Gửi lại trả về mã và thời điểm gốc, chỉ có một đơn theo mã JD gốc. |
| TC-19–TC-21 · UR 02 | Nộp V2 khi V1 đang công khai và còn hạn, thử từ chối V2, duyệt một bản sửa hợp lệ và thử khôi phục sau khởi động lại. | Giữ V1 khi bản sửa chờ hoặc bị từ chối. Chỉ một phiên bản hiệu lực sau duyệt; khôi phục đúng bản cuối đã xác nhận lưu. |
| TC-22, TC-23 · UR 04 | Gửi hai phản hồi hợp lệ cùng giây và một phản hồi muộn. Tính báo cáo từ 5 người gồm 1 có việc, 1 chưa có việc, 1 chưa rõ, 2 chưa phản hồi. | Dùng phản hồi hợp lệ có thứ tự lớn nhất. Tỷ lệ việc làm 1/2, tỷ lệ phản hồi hợp lệ 2/5. Mẫu số bằng 0 hiện “Chưa đủ dữ liệu”. |
| TC-16 · M9 | B/C chốt chi phí hai loại sai, khóa ngưỡng trên dev và chạy 300 tin giữ riêng. | Giữ ít nhất 18/20 tin lừa đảo mô phỏng để rà. Giữ nhầm tối đa 14/280 tin hợp lệ. Báo FP, FN và chi phí. |
| TC-26 · M7 | D giữ riêng ít nhất 20 câu trả lời được và 10 câu ngoài phạm vi. B khóa ngưỡng từ chối trên dev rồi chạy cùng D. | Lưu Recall@3, nguồn được truy xuất, câu trả lời, trích dẫn, lý do từ chối và các ca lỗi. |

Điều kiện bắt buộc dùng làm phép thử dev cần có căn cứ trong nội dung JD. Khi thiếu thông tin từ CV, ghi trạng thái cần xác minh. Điều kiện ưu tiên dùng để nhận xét mức phù hợp. Kết quả M9 và kết quả khớp CV–JD được đo riêng.
