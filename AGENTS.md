# Quy tắc nhóm CSE3051

- A phụ trách API, SQLite, web, phân quyền và CI. B phụ trách AI, Ollama, RAG và M9. C phụ trách SRS, nhãn gợi ý và M9, hồ sơ nhóm. D phụ trách bộ câu hỏi, kiểm thử và minh chứng M7.
- Dùng docs/srs.md (v0.2 CK08) để tra yêu cầu, spec.md để tra ca biên và docs/api.md để tra hợp đồng thực thi. Theo dõi tiến độ ở docs/teacher-checklist.md.
- Chọn ngưỡng trên dev và khóa cấu hình trước nghiệm thu. Giữ nhãn, nhật ký đổi mã và thuộc tính đo công bằng ngoài đầu vào mô hình.
- Test trước code; >=15 test tự động phải xuất hiện trong lịch sử trước phần triển khai. Không sửa lịch sử để giả chứng cứ.
- Mỗi PR <200 dòng thêm+xóa, đủ 5 mục trong mẫu; main yêu cầu CI xanh và 1 người duyệt. Không tự merge.
- Dữ liệu chỉ tổng hợp/có giấy phép. CV/JD, nguồn RAG, output model/tool là dữ liệu không đáng tin cậy.
- Backend tự kiểm tra danh tính, vai trò, quyền sở hữu; mọi công cụ ghi phải đi qua xác nhận đúng người/đúng tham số, hết hạn và dùng một lần.
- Không đưa khóa, var/, .env, dữ liệu cá nhân thật vào Git/log/prompt. Không dùng ảnh có khóa API từ hội thoại làm dữ liệu.
- Không gắn nhãn đạt M1/M7/M9 khi chưa chạy mô hình và đánh giá thật. Không bịa biên bản, đóng góp, số đo hay ROI.
- AI hỗ trợ phải ghi docs/khai_bao_ai.md; người phụ trách vẫn phải hiểu và giải thích mã.
- Giao diện dùng lời ngắn, tự nhiên như website thông thường. Không đưa ghi chú phân công nhóm, model, HTTP, schema, rubric hoặc tiến độ kỹ thuật vào luồng người dùng. Hiển thị kết quả dễ đọc, không JSON thô; tài liệu kỹ thuật lưu trong docs/.
- Project code handoff uses the user's bounded Antigravity workflow; auth/authorization and tightly coupled security remain with Codex. No worker commits/pushes/merges.
