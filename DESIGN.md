# Giao diện CK08

Thiết kế thay thế trang biểu mẫu cũ bằng cổng tìm việc xoay quanh CV. Đây là giao diện thao tác hằng ngày, ưu tiên đọc và so sánh thông tin. Nguồn yêu cầu: PRODUCT.md và brief tại outputs/CK08_Portal_redesign_2026-12-09/FRONTEND_BRIEF.md ở workspace D:/AI.

## Nền tảng thị giác

Nền sáng #f5f7fa, bề mặt trắng #ffffff, chữ xanh đậm #0f2338, chữ phụ #4a5d70, đường viền #d9e2ec. Hành động chính dùng xanh #0f7653, hover #0b5e42; nền nhấn #e8f5ef. Focus #0a58ca. Font hệ thống hỗ trợ tiếng Việt, cỡ thân 16px và line-height 1.55; không tải font ngoài.

Nội dung tối đa 1160px, khoảng đệm ngang 20px, nhóm nội dung cách 12–20px. Trang chủ (`#viec-lam`) dùng bố cục 2 cột 1/3 (`Thông tin của bạn`) + 2/3 (`Việc làm phù hợp`), màn hình nhỏ (`<= 860px`) chuyển một cột. Trang Hồ sơ (`#ho-so`) gom toàn bộ thao tác Thêm CV, chọn CV, chỉnh sửa thông tin tìm việc trong phiên và Cập nhật CV / thay PDF. Không dùng ảnh AI trang trí, dữ liệu mẫu hiển thị hay logo doanh nghiệp bịa.

## Thành phần và trạng thái

Hành động chính là Thêm CV (tại `#ho-so`) và xem Việc làm phù hợp (tại `#viec-lam`). Thông tin hồ sơ trình bày gọn, phần sửa là thứ cấp và trích đoạn nguồn đặt trong `<details>` gập ở trang Hồ sơ. Kết quả gợi ý và danh mục việc làm có thứ tự rõ, mở rộng `Xem yêu cầu` theo đúng `job_id` + `version`, tin không có lương hiển thị `Chưa nêu mức lương`. Không hiển thị tình huống mẫu hay nhãn thử nghiệm trên giao diện thường.

Điều hướng dùng các view Việc làm / Hồ sơ của tôi / Hỏi đáp / Đơn ứng tuyển. Đăng nhập nằm trong dialog gọn; việc chọn tệp trước đăng nhập không bắt người dùng chọn lại. Tác vụ ghi đơn vẫn có xác nhận riêng. Các tính năng nhà tuyển dụng/quản trị hiển thị theo vai trò được API trả về.

Nút và trường nhập có vùng chạm tối thiểu 44px, trạng thái hover/focus/disabled, nhãn rõ. Giữ ngữ nghĩa HTML, skip link, aria-live cho phản hồi bất đồng bộ, hỗ trợ giảm chuyển động. Mọi nội dung không tin cậy được dựng qua textContent/createElement.

## Kiểm chứng

Kiểm tra desktop 1440px và mobile 390px bằng trình duyệt riêng; kiểm tra nạp CV, tự điền, gọi gợi ý, sửa/thay PDF, xung đột phiên bản và đăng xuất khi phản hồi còn chờ. Bằng chứng và kết luận thực tế nằm trong báo cáo redesign; tài liệu thiết kế này không tự xác nhận kết quả kiểm thử.
