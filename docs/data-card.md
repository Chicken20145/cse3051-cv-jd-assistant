# Thẻ dữ liệu CK08

## Dữ liệu đang có và bộ nghiệm thu

| Bộ dữ liệu | Hiện có | Mục tiêu sử dụng |
|---|---|---|
| Seed API và danh mục mẫu | Seed `seed3051` trong `app/seed.py` tạo 2 CV và 2 JD trong `documents`. `app/ck08_jobs.py` tạo thêm 2 tin đã duyệt trong `job_versions` cho gợi ý. | Kiểm tra nhanh API và đối chiếu chất lượng dữ liệu. |
| Bộ Top 5 ngày 04/12 | 10 CV × 20 JD, đủ 200 điểm gốc, kèm nhãn của C cho các gợi ý được rà soát. | So sánh hai cách lọc trên bộ phát triển đã khóa. Xem [báo cáo đánh giá](evaluation.md). |
| CV tối ưu | 62 hồ sơ mô phỏng, gồm 30 dev, 30 dự kiến giữ riêng cho UR 01/UR 05 và 2 ca thiếu dữ liệu cho TC-02. | Hoàn thiện bộ 150 CV mô phỏng. Khóa danh sách 30 CV nghiệm thu và phiên bản tin trước khi chạy. |
| JD tối ưu | 200 dòng sau chuẩn hóa. Có 42 dòng thay bằng kịch bản mô phỏng, gồm 28 hợp lệ và 14 có dấu hiệu rủi ro được định nghĩa trong kịch bản. | Thử nhập, xếp hạng và sàng lọc trên dev. TC-16 dùng riêng 300 tin mô phỏng đã rà nhãn, gồm 20 dương tính và 280 hợp lệ. |
| JD mở rộng | 320 dòng, giữ nguyên 200 dòng đầu của bản tối ưu và thêm 120 tin nguồn công khai gắn nhãn làm việc “Hợp lệ”. | Lượt dev có danh mục riêng 277 tin. Tạm bỏ bốn dòng cần xác minh hạn hoặc tách chế độ/vị trí, bổ sung một tin kiểm thử ứng dụng có hạn rõ. Cố định `as_of` ngày 05/12/2026 để so sánh; chuẩn hóa lương và phụ cấp riêng khi chuyển sang API. |
| Câu hỏi RAG | D và B còn lượt thử 5 câu để kiểm tra luồng có căn cứ và ngoài phạm vi. | D giữ riêng ít nhất 20 câu có một nguồn chuẩn và 10 câu ngoài phạm vi. B chọn ngưỡng bằng tập dev có đủ hai loại câu. |

## Nguồn và các lần chỉnh lý

- `CK08_200_tin_toi_uu.xlsx` có bảng `Nhat_ky_toi_uu` nối mã mới với mã cũ. Ngoài 42 tin mô phỏng thay thế, tệp giữ 158 dòng tham chiếu từ nguồn công khai, gồm 132 dòng ghi nhãn hợp lệ và 26 dòng mang nhãn rủi ro cần xác minh. C rà nhãn theo bằng chứng trước khi dùng để đo M9.
- TC-16 dùng dữ liệu mô phỏng. Nếu lấy một tình huống từ 158 dòng để xây dựng fixture, C bỏ thông tin nhận diện, viết lại thành tin mô phỏng và xác nhận nhãn dựa trên kịch bản. Lưu bảng liên hệ với nguồn và lý do gán nhãn ngoài dữ liệu chấm.
- Nhật ký ghi 169 giá trị hạn ứng tuyển thay đổi so với bộ nguồn. Dùng hạn trong tệp tối ưu cho thử nghiệm. Khi dùng tin thật, kiểm lại hạn và trạng thái trên nguồn. Dùng mã và phiên bản tin đã khóa khi so sánh hai lượt.
- `CK08_62_ho_so_toi_uu.xlsx` ghi nhãn nhóm ngành và giới mô phỏng cho số đo công bằng. Trong 30 CV đề xuất giữ riêng có 3 nhóm ngành, mỗi nhóm 10 hồ sơ, và 2 nhóm giới, mỗi nhóm 15 hồ sơ. Tách nhãn nhóm khỏi đầu vào xếp hạng. Xem [hợp đồng chỉ số](metrics.md).
- Bảng nhãn, lý do gán nhãn, mã/thứ tự dòng và các cột nhật ký dùng để đối chiếu. Loại chúng khỏi đầu vào tính điểm để tránh lộ nhãn. Kiểm tra tin gần trùng và mã nguồn trước khi chia tập dev và giữ riêng.

## Chất lượng và lưu giữ

Giữ seed tái lập được. A chạy `python -m app.data_quality`, C đối chiếu mẫu nhỏ và ghi kết quả trước khi chốt dữ liệu. DR-02 và M5 yêu cầu kiểm tra bốn nhóm lỗi.

1. Thiếu trường bắt buộc.
2. Trùng mã hoặc dữ liệu gần trùng giữa các tập.
3. Giá trị ngoài miền cho phép.
4. Mã tham chiếu hoặc phiên bản không khớp.

Giữ hai tệp Excel làm việc ngoài Git và gói nộp. Gói nộp dùng dữ liệu nhóm mô phỏng hoặc dữ liệu có quyền phân phối, kèm seed, hướng dẫn và thẻ dữ liệu. CV thật, dữ liệu cá nhân, bí mật và tệp trong `var/` nằm ngoài bộ dữ liệu và gói nộp. A và C ghi thời hạn lưu giữ và cách xóa tại [hồ sơ quản trị](ho_so_quan_tri.md) theo OD-04.
