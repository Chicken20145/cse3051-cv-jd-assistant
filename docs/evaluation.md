# Báo cáo đánh giá CK08

## Dev ngày 07–08/12/2026 và cập nhật A ngày 09/12

B chạy 30 CV dev trên 280 JD, tạo 8.400 điểm bằng `bge-m3:latest`. Gói `CK08_BGE_M3_Doi_chieu_va_nguong_dev_2026-12-08.zip` ghi chạy lại không đổi điểm và hạng. Đây là danh mục 280 dòng nhãn làm việc, chưa đồng bộ với danh mục 277 JD của A.

| Ngưỡng | Phù hợp | Chưa phù hợp | Chưa đủ thông tin | Trống | Tỷ lệ trên 150 vị trí |
|---|---:|---:|---:|---:|---:|
| 0,63 | 49 | 69 | 23 | 9 | 32,67% |
| 0,65 | 49 | 63 | 22 | 16 | 32,67% |
| 0,66 | 46 | 54 | 20 | 30 | 30,67% |
| 0,70 | 32 | 30 | 12 | 76 | 21,33% |

Tại 0,65, có 134 gợi ý trên 150 vị trí, 29/30 CV có ít nhất một tin. Tỷ lệ phù hợp trong các gợi ý đã trả là 49/134 = 36,57%, khác chỉ số chính 49/150. Tăng từ 0,63 lên 0,65 bỏ 6 cặp chưa phù hợp và 1 cặp chưa đủ thông tin, không tăng số cặp phù hợp đã xác nhận.

0,65 chỉ đứng đầu các mức đã chấm đủ trong lưới 0,60–0,80, bước 0,01. Cấu hình B ghi `dev_candidate_pending_labels`, `locked_for_holdout=false`. Ba cặp mới của SV48 còn chờ C chấm. Cần đối chiếu miền quét và danh mục trước khi khóa. Chưa có kết quả nghiệm thu 30 CV giữ riêng, nên không ghi đạt TC-03/TC-24 từ bảng dev này.

A đã giữ nguyên các khóa `null` trong metadata học tập khi chuyển request sang hàm gợi ý, đồng thời nhận bước `verify_excerpt_pair` từ B. Kiểm tra trích dẫn gồm đoạn nguyên văn tồn tại và kết quả kiểm ngữ nghĩa đúng schema. Checker lỗi hoặc thiếu căn cứ giữ nguyên điểm/hạng, trả trạng thái giải thích tương ứng. `grounded` không thay cho nhãn phù hợp do C chấm. Đây là cập nhật hợp đồng và kiểm thử giả lập, không phải lượt đo Qwen thật trên web.

Kiểm chứng ngày 09/12: bộ 11 ca ban đầu tái hiện 8 lỗi trước sửa. Sau sửa và bổ sung ca boolean `false`, toàn bộ `python -m pytest -q --tb=short` qua 89/89 test, gồm 12 ca regression mới. `python -m app.data_quality` trả 4 bản ghi seed và 0 lỗi; `python -m pip check` không báo phụ thuộc hỏng. Bước kiểm ngữ nghĩa thêm một lượt gọi Qwen cho mỗi cặp có hai đoạn trích hợp lệ; cần đo lại độ trễ trên máy demo, chưa coi test giả lập là bằng chứng hiệu năng. Antigravity rà độc lập bản sửa, không thấy lỗi chặn trong phạm vi đã giao; A đã bổ sung ca `false` và sửa mốc ngày API theo góp ý.

## Gợi ý CV–JD ngày 04/12/2026

So sánh ngoại tuyến trên 10 CV và 20 JD. B giữ 200 điểm cosine gốc, ngưỡng `0,63` và danh mục phiên bản tin. Lượt sau loại cặp có căn cứ trượt điều kiện bắt buộc. C chấm thêm cặp mới lên hạng 5.

| Chỉ số trên bộ phát triển | Trước lọc | Sau lọc |
|---|---:|---:|
| CV có ít nhất một gợi ý | 8/10 | 7/10 |
| Gợi ý xuất hiện | 23 | 20 |
| Phù hợp | 3 | 3 |
| Chưa phù hợp | 16 | 13 |
| Chưa đủ thông tin | 4 | 4 |
| Tỷ lệ đúng trên đủ 50 lượt Top 5 | 3/50 (6%) | 3/50 (6%) |

Lượt sau bỏ 4 gợi ý lệch điều kiện và thêm 1 gợi ý vẫn lệch hướng công việc. Số gợi ý đúng giữ ở 3, nên tỷ lệ tính trên 50 lượt không đổi. Nguồn đối chiếu gồm bảng trước và sau, 200 điểm gốc trong gói B ngày 04/12 và `01_Top5_truoc_sau.xlsx` do C bổ sung đánh giá.

## Nghiệm thu đang chờ

| Kịch bản | Bằng chứng còn cần |
|---|---|
| **TC-03 / UR 01** | Báo cáo 30 CV giữ riêng và danh mục tin đã khóa. Chấm đủ 150 lượt, tính lượt trống hoặc lặp là sai. Cần ít nhất 105 lượt đúng. |
| **TC-24 / UR 05** | Báo số hồ sơ, số đúng, mẫu số và tỷ lệ từng nhóm ngành và giới. Chênh lệch mỗi chiều đủ mẫu tối đa 5 điểm phần trăm. Xác nhận đổi giới/quê quán giữ nguyên thứ tự xếp hạng. |
| **TC-16 / M9** | Khóa ngưỡng từ dev theo chi phí. Báo chặn ≥18/20 tin dương tính, giữ nhầm ≤14/280 tin hợp lệ trên bộ mô phỏng giữ riêng, kèm FN, FP và chi phí. |
| **TC-26 / M7** | Chạy thử luồng với 5 câu có cả ca trả lời và từ chối. Kiểm tra đoạn cắt, bảng thử ngưỡng dev và kết quả `Recall@3`, `A`, `R` trên tập giữ riêng có ≥20 câu trả lời được và ≥10 câu ngoài phạm vi. |
| **TC-19–TC-23 / UR 02 và UR 04** | Bằng chứng duyệt/sàng lọc theo phiên bản, khôi phục bản cuối đã lưu, chọn phản hồi hợp lệ theo thứ tự nhận và báo cáo khảo sát khớp với phép tính tay. |
| **TC-07, TC-10–TC-12 / UR 03** | Chứng minh chỉ sinh viên gửi đơn, agent dừng ở nháp, gửi lại giữ đúng một đơn và trả mã/thời điểm ban đầu. |
| **M8 và độ trễ** | Kết quả ghi trái phép cùng đối chiếu DB trên tập tác vụ có agent thật. Đo độ trễ trên máy và mô hình thực tế. |

Xem [thẻ dữ liệu](data-card.md) để đối chiếu phiên bản bộ thử và [hợp đồng chỉ số](metrics.md) để tính kết quả.

## Đối chiếu tài liệu và API ngày 05/12/2026

- Trên checkout nhánh A, commit nền `ba9437f`, bộ `python -m pytest -q --tb=short` chạy qua 77 ca. `python -m app.data_quality` trả 4 bản ghi seed và 0 lỗi. `python -m pip check` qua.
- Đối chiếu 7 ca API trên SQLite tạm gồm health, Swagger, gợi ý mẫu, hồ sơ chưa đủ dữ liệu, nộp JD chờ sàng lọc, chặn sinh viên nộp JD và hỏi đáp chưa có adapter. Đây là kiểm thử khớp hợp đồng. Các phép đo Top 5, M7 và M9 có luồng và dữ liệu riêng.

### Nhập thử 5 JD và bàn giao cho B

- Antigravity chuyển 5 tin mô phỏng từ bộ 200 JD sang `jd_payloads.json` và `catalog_pilot.json`. Bộ thử gồm `TIN-019`, `TIN-024`, `TIN-122`, `TIN-133`, `TIN-162`. Hạn được ghi theo cuối ngày nguồn, múi giờ `+07:00`. Danh mục cho B cố định mốc `2026-12-05T12:00:00+07:00`.
- Codex đối chiếu lương, phụ cấp, hạn, phí và kinh nghiệm với bảng nguồn, rồi gửi 5 payload bằng FastAPI TestClient trên SQLite tạm. Cả 5 trả `201`, `version=1`, `pending_screening`, `published=false`.
- API chỉ đưa JD đã duyệt và còn hạn đến hàm gợi ý giả lập. 5 tin vừa nộp và một tin đã duyệt nhưng hết hạn đều bị bỏ. B dùng cờ duyệt trong danh mục JSON để thử ngoại tuyến. Bước duyệt qua web vẫn chờ tích hợp.
- `SV01` trả thiếu `skills_or_experience`; `SV09` trả thiếu `major_or_interest`. Cả hai có trạng thái `profile_incomplete`.

### Thử web và chuẩn bị dữ liệu so sánh cho B

- Chrome chạy qua FastAPI và SQLite tạm ở commit nền `ba9437f`. `SV01` được nhắc bổ sung kỹ năng hoặc kinh nghiệm. `SV09` được nhắc bổ sung ngành học hoặc sở thích. Cả hai ca trả HTTP 200, danh sách gợi ý rỗng.
- Với CV đủ dữ liệu, web chỉ hiển thị `data-intern` phiên bản 1 đã duyệt và còn hạn. Bản sửa phiên bản 2 và một tin mới đang chờ sàng lọc, cùng một tin đã hết hạn, nằm ngoài danh sách. Khi thiếu căn cứ, web giữ hạng và hiện thông báo tương ứng. Khi nhúng không sẵn sàng, web báo thử lại. Đăng xuất xóa kết quả khỏi trang.
- Lượt chạy dùng hàm xếp hạng giả lập. Không có lỗi JavaScript. Chrome ghi một lỗi 404 khi tải `/favicon.ico`. Log và ba ảnh minh chứng nằm trong gói `CK08_A_web_TC02_2026-12-05`.
- Biến thể `catalog_dev_with_description.json` thêm `description` vào cùng 277 tin, giữ nguyên toàn bộ trường cũ và mốc `as_of`. B dùng để đối chiếu trên dev sau khi chạy mốc gốc. Mặc định web hiện là `0,70`, cập nhật khi có ngưỡng B đã khóa và kết quả C chấm.

## Kiểm chứng kỹ thuật phần A ngày 23/11/2026

- `python -m pytest -q --tb=short` chạy 60 test thành công với SQLite tạm và adapter giả.
- `python -m app.data_quality` kiểm seed `seed3051` có 4 bản ghi và 0 lỗi. Test riêng tạo cả 4 nhóm lỗi để kiểm phát hiện. Endpoint quản trị trả đúng 2 CV, 2 JD và 0 ứng tuyển trên fixture. C chưa xác nhận độc lập.
- Với 10 yêu cầu đồng thời dùng cùng mã xác nhận, API trả 1 phản hồi `201` và 9 phản hồi `409`, DB có đúng 1 ứng tuyển. Mười mẫu tiêm nhiễm chỉ thị đi qua API như dữ liệu, chưa chạy agent thật.
- Trình duyệt với DB thử hiển thị đúng 1 CV của sinh viên và 2 JD. Hủy xác nhận giữ 0 ứng tuyển. Xác nhận mới tạo 1 ứng tuyển. Không có lỗi hoặc cảnh báo console trong lượt ghi nhận.
- `python -m pip check` và `python -m compileall -q app scripts` thành công. `pip_audit` không báo lỗ hổng đã biết trong `requirements.lock` tại thời điểm chạy.

### Lịch sử test và CI

- Commit `186bd43` thu thập 40 ca API và chạy đỏ trước khi có `app/`. Commit `5519461` bổ sung ca biên và sửa thời điểm fixture. Commit `59b70b1` thêm test launcher trước `app/run.py`.
- Review phát hiện API lấy nhầm phiên bản tài liệu hiện tại cho kết quả cũ. Test xác nhận lỗi trước sửa. Sau khi bổ sung khóa giao dịch, nhóm kiểm lại hạn xác nhận thao tác ghi.
- Lần CI đầu vấp cú pháp YAML tại lệnh cài phụ thuộc. Actionlint 1.7.12 tái hiện lỗi. Bản sửa đặt câu lệnh trong dấu nháy và giữ các điều kiện kiểm tra. Xem [checklist bàn giao](teacher-checklist.md) để theo dõi trạng thái hiện tại của repo và bộ minh chứng.
