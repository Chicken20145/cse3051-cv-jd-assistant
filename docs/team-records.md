# Hồ sơ nhóm cần lập thật — C sở hữu

Đây là hướng dẫn biểu mẫu, không phải hồ sơ cuộc họp hay đóng góp đã xảy ra. C cần tên thật/mã SV/nhóm/hạn nộp và mẫu đính kèm từ giảng viên.

| Hồ sơ cần có | Trường cần ghi từ thực tế | Cách lưu |
|---|---|---|
| Cam kết nhóm | Thành viên, vai trò A/B/C, đầu việc, thời gian, quy tắc review/trễ hạn, xác nhận của cả ba | docs/team/cam_ket.md khi có thông tin |
| Ít nhất 4 biên bản | Ngày/giờ, người dự, quyết định, người chịu trách nhiệm, hạn và liên kết issue/PR/bằng chứng | docs/team/hop_01.md..hop_04.md sau mỗi họp |
| 3 nhật ký tuần | Mỗi người làm gì, commit/PR, kết quả, vướng mắc và kế hoạch tiếp | docs/team/tuan_01.md..tuan_03.md |
| Đánh giá chéo riêng | Theo mẫu thầy, phản ánh đóng góp có bằng chứng; không công khai nhận xét cá nhân trong repo | Nộp riêng đúng yêu cầu |
| Khai báo AI | Công cụ/model, câu hỏi/đầu việc, đầu ra giữ lại, người sửa/kiểm chứng, file và test | docs/khai_bao_ai.md |

## 10 câu hỏi dự kiến cho bảo vệ

1. Vì sao tách vai trò phát triển và vai trò sản phẩm? → docs/api.md.
2. Vì sao model không được cấp quyền ghi? → app/security.py, test_agent_abuse_cannot_write.
3. Xác nhận ràng buộc đúng tham số thế nào? → parameter_hash, prepare_confirmation, create_application.
4. Mười yêu cầu cùng lúc có tạo trùng không? → test_ten_concurrent_retries_create_one_record.
5. Test có trước code thật không? → commit186bd43 và docs/evidence/test-first.md.
6. CORS và lỗi HTTP được kiểm ở đâu? → app/main.py, test_cors_denies_unlisted_origins.
7. Bằng chứng quote đúng có đủ chứng minh RAG đúng không? → docs/api.md; cần B/C đo M7.
8. Recall@3 có tính câu ngoài phạm vi vào mẫu số không? → docs/metrics.md.
9. Vì sao chọn ngưỡng trên dev rồi khóa trước holdout? → docs/roi.md; B/C phải có số đo.
10. Các hạn chế hiện tại và điều kiện dừng là gì? → docs/evaluation.md, docs/ho_so_quan_tri.md.

Cả ba cần giải thích sản phẩm, không chỉ phần mình. Chuyển các bằng chứng hoàn tất thành tối đa 10 slide; chưa có video/slide và không ghi đã hoàn thành.
