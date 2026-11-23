# Bằng chứng phần A — 23/11/2026

Đây là kết quả kỹ thuật của repo khởi tạo, chưa phải nghiệm thu toàn bộ đề tài hoặc chất lượng AI.

## Kiểm chứng tại máy A

- `python -m pytest -q --tb=short`: **60 passed**, SQLite tạm riêng từng ca, không dùng khóa cloud hoặc model thật.
- `python -m app.data_quality`: seed3051, 4 bản ghi, errors=[]; test riêng cố ý thêm đủ 4 nhóm lỗi để kiểm phát hiện.
- `python -m pip check`: không xung đột dependency.
- `python -m compileall -q app scripts`: thành công.
- `python -m pip_audit --disable-pip --no-deps -r requirements.lock`: không phát hiện lỗ hổng đã biết tại lần chạy này; kết quả JSON ở var/ không đưa lên Git. Không tương đương bảo đảm không có lỗ hổng mới.
- Kiểm tra concurrency: 10 yêu cầu cùng mã xác nhận, 1×201 +9×409, DB đúng1 ứng tuyển.
- 10 nội dung injection được lưu như dữ liệu, không tạo ứng tuyển khi AI chưa cấu hình. Kiểm hợp đồng adapter giả bổ sung output sai, quote giả, timeout, quyền kết quả và snapshot phiên bản. Chưa chứng minh prompt injection với model/RAG thật.
- SQL fixture kiểm tay bởi Codex: 2CV +2JD +0ứng tuyển trước chạy; endpoint admin trả đúng2/2/0, test literal độc lập. **C chưa đối chiếu và ký xác nhận**. Biểu đồ admin dùng gốc0, đơn vị bản ghi, không biểu diễn chất lượng AI.
- TestClient không đo độ trễ thực tế trên máy16/24GB. Latency/Ollama/cloud chưa đo.

## Lịch sử test trước code

Commit `186bd43` chứa spec và40 ca API, chưa có app/. Collect được40 ca; chạy RED vì chưa có implementation. Commit `5519461` bổ sung boundary/tooling và sửa đồng hồ fixture sang thời gian seed thực, không bỏ assertion. Commit `59b70b1` ghi test launcher trước app/run.py. Không rewrite lịch sử. Các snapshot RED không phải CI xanh.

Reviewer độc lập phát hiện và Codex sửa việc GET kết quả cũ lấy version nguồn hiện tại; test đã chứng minh lỗi2!=1 trước sửa. Citation section hiện chỉ nhận `document`, chưa tuyên bố phân mảnh M7. TTL ghi được kiểm lại sau khi có khóa giao dịch DB.

## Kiểm thử trình duyệt

Trình duyệt thật tại127.0.0.1:8000 với DB kiểm thử riêng: đăng nhập student, xem đúng1CV của mình và2JD; mở xác nhận, hủy, danh sách ứng tuyển vẫn0; mở xác nhận mới và tạo đúng1ứng tuyển. Không có console error/warning trong luồng này. Thay nội dung giao diện theo yêu cầu người dùng: lời ngắn, bỏ ghi chú phân công/kỹ thuật, hiển thị kết quả thành nội dung đọc được thay JSON. Cần rà lại sau mọi thay đổi.

## GitHub và giới hạn bàn giao

Repo riêng tư: https://github.com/Chicken20145/cse3051-cv-jd-assistant. Đã đọc lại cấu hình máy chủ: main bắt buộc status `tests`, nhánh phải cập nhật,1reviewer, hủy review cũ, áp dụng cả admin, cấm force-push/xóa và yêu cầu giải quyết thảo luận. Chưa mời GV/B/C vì chưa có username chính xác; chưa có đóng góp thực tế từ B/C, dữ liệu vàng, đánh giá M7/M9, chính sách lưu/xóa chốt,4biên bản/3nhật ký, video/slide hoặc tagv1.0. Starter ZIP và trang đề tài chi tiết chưa có.

CI baseline bị GitHub từ chối trước khi tạo job vì YAML command có `: ` trong `--only-binary=:all:`. Actionlint1.7.12 tái hiện chính xác tại dòng25. PR sửa chỉ quote command, giữ toàn bộ test/gates; không bỏ kiểm tra để xanh và không bypass bảo vệ main. PR cần một thành viên khác duyệt và merge theo quy trình, Codex không tự merge.
