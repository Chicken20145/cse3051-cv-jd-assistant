# Đặc tả thực thi phần A — 23/11/2026

Đây là phần A, bổ sung SRS nháp 0.1, chưa thay thế nghiệm thu AI của B/C.
Quyết định triển khai A: văn bản 1–20.000 ký tự; PDF tối đa 2 MiB/30 trang có lớp chữ; xác nhận 300 giây. Tài khoản demo hết hạn sau 7 ngày, chỉ dùng dữ liệu tổng hợp. Các giới hạn là lựa chọn nhóm, không phải số thầy giao.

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
| Hồ sơ Năm 4, Năm cuối hoặc Mới tốt nghiệp | Gọi gợi ý với `education` chứa đủ khóa | Giữ giá trị `null` bên trong `education` khi chuyển vào B. |
| CV/JD Python mẫu hoặc câu hỏi ngoài nguồn | Chạy launcher với `--with-ollama` | Chấm hồ sơ có bằng chứng; trả trích dẫn nguyên văn từ JD hoặc từ chối khi nguồn không đủ. Khi Ollama lỗi, báo không sẵn sàng; không sinh điểm hoặc trích dẫn giả. |
| M9 trả điểm đúng ngưỡng, dưới ngưỡng, sai phiên bản hoặc lỗi | Nộp phiên bản tin | Giữ rà soát, chờ duyệt hoặc vẫn chờ sàng lọc tương ứng. Bản mới vẫn chờ chuyên viên xử lý. |
| Lương tối thiểu cao hơn tối đa, hay lương/phụ cấp không nêu | Nộp phiên bản tin | Khoảng đảo trả 422. `not_stated` hợp lệ. |

Kiểm thử API thật qua TestClient và SQLite tệp riêng từng ca. Thử nghiệm đồng thời dùng 10 luồng và cùng cơ sở dữ liệu. Ca injection chỉ chứng minh API không tự thực thi văn bản khi chưa có AI; B/C phải bổ sung thử nghiệm model/tool/RAG thực tế.
