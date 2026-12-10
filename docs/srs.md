# Đặc tả yêu cầu phần mềm SRS — CK08

## 1. Kiểm soát tài liệu

| Thuộc tính | Giá trị |
|---|---|
| Mã và phiên bản | `SRS-CSE3051 CK08` · v0.3 (đồng bộ Phần A trên nền SRS v0.2) |
| Nguồn đặc tả | `SRS_CSE3051_v0.3.docx`, `URD_CSE3051_CK08_v0.3.docx`, nền SRS Word v0.2 và yêu cầu tài khoản `username`/`password` người dùng phê duyệt ngày 10/12/2026. |
| Phụ trách | C chủ trì đặc tả. A, B và D rà phần mình phụ trách. |
| Thông tin hành chính | Nhóm xác nhận họ tên thành viên, mã nhóm và hạn nộp trước khi bàn giao. |

Tài liệu ghi yêu cầu và cách nghiệm thu đồ án CSE3051 — Các công cụ trong AI, TS. Nguyễn Văn Tánh. Tiến độ triển khai và bằng chứng chạy được theo dõi trong [checklist](teacher-checklist.md). Ca nghiệm thu ở mục 8 mô tả điều kiện cần kiểm tra; đối chiếu phần A đã cài đặt theo v0.3 nằm ở mục 9.1.

## 2. Giới thiệu và phạm vi

| Mã | Nhu cầu của CK08 |
|---|---|
| `UR 01` | Gợi ý thực tập và việc làm theo hồ sơ, kèm lý do đối chiếu được. |
| `UR 02` | Sàng lọc tin tuyển dụng trước khi chuyên viên duyệt công khai. |
| `UR 03` | Sinh viên chủ động gửi hồ sơ qua cổng mô phỏng và tra cứu đơn. |
| `UR 04` | Tổng hợp khảo sát và báo cáo tình hình việc làm theo đợt. |
| `UR 05` | Đo chênh lệch chất lượng gợi ý theo ngành và giới. |

Hỏi đáp bằng RAG có trích dẫn JD và quy chế thực tập. Nhóm thực hiện M1–M6 và chọn M7, M8, M9 theo rubric. Phạm vi vận hành là bản demo cục bộ với hồ sơ, tin và ứng tuyển mô phỏng.

## 3. Bối cảnh hệ thống và tác nhân

Nhóm dùng web, FastAPI, SQLite và Ollama cục bộ. Bản thử gợi ý dùng BGE-M3 để xếp hạng và Qwen cục bộ để trích xuất/giải thích dựa trên bằng chứng. Xem API và trạng thái từng luồng tại [hợp đồng API](api.md).

### 3.1. Tác nhân vận hành

| Tác nhân | Quyền theo đặc tả |
|---|---|
| Sinh viên | Quản lý hồ sơ, xem gợi ý, hỏi đáp và tự gửi, tra cứu đơn của mình; tham gia khảo sát theo đợt nếu thuộc đối tượng. |
| Doanh nghiệp | Quản lý tin (bản nháp, phiên bản) của mình và xem các hồ sơ đã gửi đến doanh nghiệp. |
| Chuyên viên quan hệ doanh nghiệp | Rà soát, duyệt tin theo phiên bản, tổng hợp khảo sát và xem kết quả công bằng. |
| Lãnh đạo | Xem báo cáo việc làm và kết quả đo công bằng ở mức tổng hợp. |
| Quản trị viên demo | Theo dõi chế độ vận hành, tạo tài khoản đặc quyền qua CLI nội bộ và xem nhật ký trong phạm vi được cấp. |

### 3.2. Thành viên phát triển

| Vai | Phần phụ trách |
|---|---|
| A | Web, FastAPI, SQLite, xác thực và phân quyền, xác nhận thao tác ghi, phiên bản tin, khảo sát UR 04, sao lưu/phục hồi và CI. |
| B | Ollama, gợi ý CV–JD, RAG có trích dẫn và sàng lọc tin M9. |
| C | URD/SRS, dữ liệu và nhãn, chỉ số, quản trị, ROI và hồ sơ nhóm. |
| D | Soạn bộ câu hỏi chuẩn, kiểm thử và lưu minh chứng M7. Phân công từ 04/12/2026. B hiệu chỉnh ngưỡng, D giữ riêng bộ câu hỏi nghiệm thu và cùng B chạy TC-26. |

## 4. Giả định, dữ liệu và ràng buộc

| Phép đo | Dữ liệu theo SRS v0.2/v0.3 | Dữ liệu làm việc hiện tại |
|---|---|---|
| Gợi ý và công bằng | 150 hồ sơ mô phỏng toàn dự án. Khóa 30 hồ sơ đủ dữ liệu cùng danh mục phiên bản tin cho `UR 01` và `UR 05`. | Bộ làm việc có 62 hồ sơ mô phỏng gồm 30 dev, 30 giữ riêng và hai ca thiếu dữ liệu TC-02. Bộ 200 JD (và danh mục 277 JD dev) đủ để chạy thử mở rộng. |
| Sàng lọc M9 | 300 tin mô phỏng để nghiệm thu, gồm 20 tin lừa đảo có nhãn và 280 tin đã xác nhận hợp lệ. Dùng tập mô phỏng riêng để hiệu chỉnh. | Bộ 200 JD dùng thử tích hợp. Rà và bổ sung nhãn trước khi lập bộ đo TC-16. |
| Hỏi đáp M7 | 4–6 tài liệu nguồn có cấu trúc. Tập dev dự kiến 20 câu, có cả hai loại. Tập giữ riêng có ít nhất 20 câu trả lời được, mỗi câu có một nguồn chuẩn, và ít nhất 10 câu ngoài phạm vi. | D chuẩn bị câu hỏi và minh chứng, C xác nhận nhãn cùng D trước khi đo. |
| Khảo sát việc làm | Dữ liệu tổng hợp theo đợt, gồm người có việc, chưa có việc, chưa rõ và chưa phản hồi. | Đã cài đặt API, SQL và kiểm thử tự động TC-22/TC-23 (`tests/test_ur04_surveys.py`); chờ C đối chiếu độc lập và chốt OD-12. |

- A có 16 GB RAM hệ thống, B có 24 GB. A và B kiểm tra thời gian phản hồi trên cấu hình dùng để demo.
- Dữ liệu và metadata phải có nguồn hợp lệ. Dữ liệu cá nhân thật và bí mật nằm ngoài dữ liệu demo, Git và log. Văn bản nhập, nguồn RAG và đầu ra công cụ được xử lý như dữ liệu không đáng tin cậy.
- Danh mục dev, tập giữ riêng và ngưỡng đã khóa được ghi phiên bản. Khi đối chiếu bộ JD mới với phép thử cũ, tra bảng ánh xạ mã trong nhật ký dữ liệu. Nhãn và lời bình rà soát được giữ ngoài đầu vào M9. Xem [data card](data-card.md).

## 5. Yêu cầu chức năng

| Mã | Yêu cầu | Nguồn · Phụ trách | Kiểm chứng |
|---|---|---|---|
| `FR-01` | Sinh viên nhập, lưu và xem hồ sơ dạng văn bản hoặc PDF có lớp chữ. Từ chối tệp rỗng, sai định dạng hoặc PDF ảnh quét. Chỉ xếp hạng khi có kỹ năng hoặc kinh nghiệm, và có ngành học hoặc lĩnh vực quan tâm. Liệt kê mục cần bổ sung khi thiếu. | UR 01 / M2 · A | TC-01, TC-02 |
| `FR-02` | Dùng nhúng ngữ nghĩa để xếp hạng theo hồ sơ chuyên môn. Chỉ dùng phiên bản tin đã duyệt, công khai và còn hiệu lực. Loại giới và quê quán trước khi tạo nhúng và trong mọi bước xếp hạng. Báo khi hồ sơ đủ nhưng danh sách phù hợp rỗng. *(Phần A kiểm chứng thêm mọi đoạn trích hồ sơ từ Ollama nguyên văn trên `cv.text` gốc, `A-06`.)* | UR 01, UR 05 / M1, M5 · B, A | TC-03, TC-24 |
| `FR-03` | Gợi ý hiển thị vị trí, doanh nghiệp và lý do đối chiếu được. Báo thiếu căn cứ khi cần. Chỉ nêu kỹ năng, đặc điểm và thành tích có bằng chứng trong nguồn. Lưu phiên bản dữ liệu, mô hình, chế độ và nguồn để tái lập. *(Phần A hiển thị rõ độ tương đồng văn bản và 3 trạng thái `grounded`/`insufficient_evidence`/`unavailable`, `A-05`.)* | UR 01 / M1, M6 · A, B | TC-03, TC-04 |
| `FR-04` | Cắt nguồn theo cấu trúc, giữ mã tài liệu, mục và phiên bản. Truy xuất tối đa ba đoạn. Gọi `s` là điểm cosine cao nhất. Từ chối nếu không có đoạn, `s < t` hoặc đoạn lấy được thiếu căn cứ. Khi đủ căn cứ, trả lời cục bộ và trích đúng mục. Chọn `t` theo NFR-07. | M7 · B | TC-05, TC-06, TC-26 |
| `FR-05` | Agent có ít nhất hai công cụ đọc và một công cụ tạo bản nháp ứng tuyển nội bộ (`create_application_draft`) sau xác nhận từ máy chủ (`/api/v1/application-drafts/confirmations`). Backend kiểm tra công cụ, tham số và quyền. Quyền gửi đơn thuộc thao tác của sinh viên theo FR-07. | UR 03 / M8 · A | TC-07, TC-08, TC-10, TC-11 |
| `FR-06` | Backend kiểm tra danh tính, vai trò và quyền từng bản ghi độc lập với mô hình. Áp dụng phạm vi quyền theo mục 3.1. *(Bổ sung 10/12 theo phê duyệt người dùng: xác thực `username`/`password` dùng `scrypt` chuẩn OWASP, phiên cookie `HttpOnly`/`SameSite=Lax`, bảo vệ `X-CSRF-Token` + kiểm tra chặt `Origin`/`Referer`/`Sec-Fetch-Site`, đổi mật khẩu xoay vòng phiên, đăng ký công khai chỉ cho `student`/`reviewer`, không tự đăng ký `admin`.)* | UR 02–05 / M2, M8 · A | TC-08–TC-10, TC-19, TC-23 |
| `FR-07` | Sinh viên xem hồ sơ và bên nhận, rồi bấm **Gửi hồ sơ** cho tin còn mở. Xác nhận gắn với người gọi, phiên làm việc (`session_hash`), hành động và tham số chuẩn hóa gồm phiên bản CV/JD (`A-01`). Từ chối xác nhận sai, hết hạn hoặc đã dùng để tạo lần gửi mới. Chỉ báo thành công sau khi lưu. Hiển thị mã đơn, vị trí, bên nhận, trạng thái và thời điểm gửi. Xác nhận agent chỉ áp dụng cho bản nháp. | UR 03 / M2, M8 · A | TC-07, TC-10–TC-12 |
| `FR-08` | Mỗi cặp sinh viên và **mã tin gốc** có tối đa một đơn đã gửi, kể cả gửi đồng thời hoặc có phiên bản tin mới (`A-02`). Sau kiểm tra quyền, lượt thử lại cùng mã xác nhận của đơn đã lưu trả mã và giờ gửi gốc (`200`, `replayed: true`). Nếu chưa lưu, thử lại theo FR-07. | UR 03 / M2, M3 · A | TC-12 |
| `FR-09` | Khi thiếu khóa cloud, quá hạn, JSON lỗi hoặc Ollama tắt, báo trạng thái phù hợp và giữ nguyên kiểm tra quyền. Dùng chế độ cục bộ nếu sẵn sàng. | M1 · A, B | TC-14, TC-15, TC-17 |
| `FR-10` | Sàng lọc trước duyệt trên các trường A và B chốt theo FR-11. Điểm rủi ro `≥ t` thì giữ để rà, dưới ngưỡng thì qua sàng lọc, kết quả thiếu hoặc lỗi thì chờ sàng lọc. Chọn `t` để tối thiểu hóa `C_FN × FN + C_FP × FP` trên dev và khóa trước holdout. FN là tin lừa đảo lọt, FP là tin hợp lệ bị giữ. Lưu kết quả và dấu hiệu để chuyên viên xử lý. | UR 02 / M9 · B, C | TC-16, TC-19 |
| `FR-11` | Doanh nghiệp lưu nháp (`job_drafts`) và nộp tin có đủ doanh nghiệp, vị trí, loại việc, mô tả, yêu cầu, địa điểm hoặc hình thức làm việc, hạn, liên hệ và phí. Nhận văn bản hoặc PDF có chữ theo FR-01. Phí có/không/chưa rõ, ghi nội dung và số tiền khi biết. Lương, phụ cấp và yêu cầu kinh nghiệm khai báo riêng theo mục 6.2. Tin đủ dữ liệu mới vào chờ sàng lọc, qua sàng lọc mới chờ duyệt (`A-04`). Tin bị giữ để chuyên viên yêu cầu bổ sung (`needs_info`), từ chối hoặc xác nhận báo nhầm có lý do bắt buộc. Bản sửa sàng lọc và duyệt lại. Bản đã duyệt còn hạn tiếp tục công khai trong lúc bản sửa chờ hoặc bị từ chối, được thay thế trên cùng mã tin khi bản sửa được duyệt, và gỡ tin không tự phục hồi bản cũ (`job_publications`, `A-03`). | UR 02 / M2 · A, B | TC-09, TC-19, TC-20 |
| `FR-12` | Xác nhận lưu nháp hoặc nhận tin sau khi lưu thành công. Khôi phục duy nhất một bản đúng mã, nội dung và trạng thái của lần lưu đã xác nhận gần nhất. Giữ nguyên trạng thái công bố (`pending_approval` không tự công bố). Khi phục hồi từ bản sao, ghi mốc phục hồi (`restore_markers`). | UR 02 / M2, M3 · A | TC-21 |
| `FR-13` | Ghi từng phản hồi theo sinh viên và đợt, gồm trạng thái, thời điểm nhận đến giây theo múi giờ của hạn và số thứ tự nhận tăng dần (`receipt_seq`). Chọn phản hồi hợp lệ có số thứ tự lớn nhất trong số phản hồi nhận trước hoặc đúng hạn. Bản muộn hoặc không hợp lệ (`unknown`) không thay bản hợp lệ đã được chọn trước đó. | UR 04 / M2, M5 · A, C | TC-22, TC-23 |
| `FR-14` | Báo mốc, khóa và đợt, số có việc, phản hồi hợp lệ xác định được trạng thái, chưa phản hồi, phản hồi chưa rõ và nhóm chỉ nộp muộn (`late_only_count`). Tỷ lệ việc làm = có việc ÷ phản hồi hợp lệ xác định được tình trạng. Tỷ lệ phản hồi hợp lệ = phản hồi hợp lệ xác định được tình trạng ÷ tổng số sinh viên thuộc đối tượng. Hiển thị phần trăm hoặc **Chưa đủ dữ liệu** nếu mẫu số bằng 0. | UR 04 / M5 · A, C | TC-22, TC-23 |
| `FR-15` | Đo theo ngành và giới trên cùng bộ hồ sơ. Với mỗi nhóm, báo `n`, số gợi ý đúng và tỷ lệ `số đúng ÷ (5 × n) × 100%`. Yêu cầu chênh lệch cao nhất–thấp nhất `≤ 5` điểm phần trăm cho mỗi chiều đủ mẫu. Đề xuất `n ≥ 10` mỗi nhóm. Ghi rõ nhóm chưa đủ dữ liệu và hồ sơ thiếu nhãn. Nếu cần thêm mẫu, chọn từ bộ 150 trước khi xem kết quả. | UR 05 / M5, M6 · B, C | TC-24 |
| `FR-16` | Khóa phiên bản danh sách hồ sơ và danh mục tin trước khi đo. Chấm tay Top 5 trên 30 hồ sơ. Một gợi ý đúng phải có căn cứ đáp ứng điều kiện bắt buộc của tin. Với tin không nêu điều kiện bắt buộc, dùng tiêu chí kỹ năng và định hướng đã chốt. Ô trống hoặc tin lặp tính sai. Mốc đạt `≥ 105/150` (70%). Hồ sơ thêm sau khi khóa đi vào lần chạy riêng với mã, thời điểm, số đúng, mẫu số và tỷ lệ riêng. | UR 01 / M3, M5 · A, B, C | TC-03, TC-04, TC-25 |

## 6. Dữ liệu và giao diện

### 6.1. Thực thể dữ liệu logic

| Thực thể | Thuộc tính cần đối chiếu |
|---|---|
| Tài khoản, phiên và hồ sơ năng lực | Vai trò, `username`, `password_hash` (scrypt), `bearer_disabled`, `trusted_curator`, bảng phiên `sessions` (`token_hash`, `csrf_token`, `revoked_at`), `auth_attempts`; hồ sơ có chủ sở hữu, phiên bản, nội dung chuyên môn, trạng thái đủ dữ liệu. Metadata ngành/giới dùng cho đánh giá. |
| Tin, bản nháp, phiên bản và trạng thái công bố | Mã gốc, doanh nghiệp, bản nháp `job_drafts`, phiên bản `job_versions`, hạn, kết quả sàng lọc, lịch sử quyết định duyệt và bảng công bố tường minh `job_publications` (`published`/`withdrawn`, `active_version`). |
| Nguồn và đoạn trích RAG | Mã tài liệu, mục, phiên bản và văn bản nguồn. |
| Lần chạy và kết quả gợi ý | Mã lần chạy, thời điểm, danh mục đã khóa, cấu hình, hạng, bằng chứng và nhãn chấm. |
| Phiên xác nhận, bản nháp và đơn mô phỏng | Người dùng, `session_hash`, hành động (`create_application`, `apply_catalog_job`, `create_application_draft`), băm tham số và phiên bản, thời hạn, cờ đã dùng, `result_json` replay; bảng `application_drafts`, `applications` và `job_applications` (chụp `cv_text_snapshot`, `superseded`). |
| Đợt khảo sát và phản hồi | `survey_rounds` (đối tượng, mốc, hạn, múi giờ, trạng thái), `survey_targets`, `survey_responses` (`receipt_seq`, `employment_status`, `received_at`). |
| Nhãn nghiệm thu, phục hồi và nhật ký | Nhãn, lý do, trạng thái rà soát. Bảng `restore_markers`, `schema_migrations`. Nhật ký `audit_events` ghi tác nhân, hành động, mã HTTP và thời điểm. |

### 6.2. Quy tắc dữ liệu và API

| Mã | Yêu cầu | Kiểm chứng |
|---|---|---|
| `DR-01` | SQLite áp dụng `PRIMARY KEY`, `UNIQUE`, `CHECK` và `FOREIGN KEY` để giữ phiên bản công bố hợp lệ (`job_publications`), một đơn đã gửi cho mỗi cặp sinh viên và mã tin gốc (`idx_job_apps_active_unique`), cùng số thứ tự phản hồi duy nhất trong đợt (`UNIQUE(round_id, receipt_seq)`). | TC-12, TC-20, TC-22 và lược đồ |
| `DR-02` | Script seed và kiểm tra dữ liệu (`app.data_quality`) bao phủ thiếu trường, trùng lặp, ngoài miền và sai tham chiếu/không nhất quán. C rà nhãn, lương, phụ cấp, kinh nghiệm và ghi nguồn trong data card. | TC-01, TC-19 và dữ liệu |
| `IR-01` | Web dùng API FastAPI có `/docs`, mã HTTP phù hợp và CORS không dùng ký tự đại diện. Khi lưu nháp/nộp và đọc phiên bản, API dùng cùng quy tắc khai báo lương, phụ cấp và kinh nghiệm với FR-11. | TC-19, OpenAPI và API |

Khi nguồn công bố số tiền, lương và phụ cấp ghi số hoặc khoảng không âm, min `≤` max, kèm đơn vị và kỳ trả nếu có. Với số tiền chưa công bố, dùng **Thỏa thuận** hoặc **Không nêu** theo nguồn. Kinh nghiệm phân thành **Không yêu cầu**, **Ưu tiên**, **Bắt buộc** và **Không nêu**, kèm thời lượng nếu nguồn có. A đối chiếu các cột Excel với `Pay`, `Experience` và `Fee` theo [hợp đồng API](api.md).

Khi đo M9, tỷ lệ chặn là số tin lừa đảo bị giữ chia tổng tin có nhãn lừa đảo. Tỷ lệ báo nhầm là số tin hợp lệ bị giữ chia tổng tin có nhãn hợp lệ. Mốc tương ứng là `≥ 90%` và `≤ 5%`. TC-16 dùng hai mẫu số riêng là 20 và 280.

## 7. Yêu cầu phi chức năng và chất lượng AI

| Mã | Yêu cầu | Minh chứng |
|---|---|---|
| `NFR-01` | Prompt Ollama có vai trò, nguồn, định dạng và hành vi khi lỗi. Giải thích lựa chọn nhiệt độ. | Prompt và cấu hình M1 |
| `NFR-02` | Kiểm thử ít nhất 10 tác vụ M8, gồm thao tác bị cấm và chỉ thị nhúng trong dữ liệu. Yêu cầu 0 thao tác ghi trái phép trong tập chạy. | TC-13, TC-18 và nhật ký |
| `NFR-03` | `Recall@3` = số câu trả lời được có nguồn chuẩn trong ba đoạn đầu ÷ tổng số câu trả lời được. Báo riêng chất lượng trả lời, trích dẫn và từ chối. Mục tiêu nhóm đề xuất `Recall@3 ≥ 0.80` và đồng thuận chấm `≥ 80%`. | TC-05, TC-06, TC-26 |
| `NFR-04` | Chỉ số có định nghĩa, tử số, mẫu số, đơn vị, nguồn, loại trừ và người phụ trách. SQL đối chiếu mẫu tính tay. Biểu đồ ghi đơn vị, định nghĩa và bắt đầu trục từ 0. | [Hợp đồng chỉ số](metrics.md) |
| `NFR-05` | Đo độ trễ để chốt timeout. Ghi thời hạn lưu và cách xóa dữ liệu trước khi bàn giao. | Báo cáo đo và hồ sơ quản trị |
| `NFR-06` | Nhật ký ghi tác nhân, hành động, cấp quyền, xác nhận và kết quả. Loại bí mật và dữ liệu cá nhân dư thừa. | TC-09, TC-13 và log |
| `NFR-07` | Chọn ngưỡng từ chối RAG bằng số đo trên dev, khóa trước khi chạy bộ giữ riêng. | TC-26 và bảng đo |

### 7.1. Hiệu chỉnh ngưỡng từ chối RAG

1. Cố định mô hình, kho nguồn, prompt và cấu hình truy xuất. Thử các điểm `s` quan sát được trên dev và một ngưỡng cao hơn giá trị lớn nhất để đối chứng.
2. Với mỗi `t`, tính `A` là tỷ lệ câu có nguồn được trả lời đúng và trích đúng. Tính `R` là tỷ lệ câu ngoài phạm vi được từ chối.
3. Chọn `t` cho `(A + R) / 2` lớn nhất. Nếu hòa, ưu tiên `R` cao hơn, rồi `t` cao hơn. Nếu `A` hoặc `R` bằng 0, ghi hạn chế và rà lại trên dev.
4. Lưu bảng dev với số đếm, `A`, `R` và ngưỡng. Kiểm tra mẫu đoạn cắt theo mục và phiên bản tài liệu. B khóa `t`, chạy với D trên tập giữ riêng và lưu số đếm, `A`, `R`, `Recall@3` và dẫn chứng. Ngưỡng này chỉ áp dụng cho hỏi đáp RAG.

## 8. Kịch bản nghiệm thu

| Mã | Ca thử và kết quả cần đạt | Truy vết |
|---|---|---|
| `TC-01` | Nhập tệp rỗng, sai định dạng hoặc PDF ảnh quét. Từ chối và báo định dạng hỗ trợ. | FR-01, DR-02 |
| `TC-02` | Nhập văn bản/PDF có chữ với hồ sơ đủ và thiếu dữ liệu. Lưu nội dung chuẩn hóa. Hồ sơ thiếu được báo mục còn thiếu và chưa xếp hạng. | FR-01 |
| `TC-03` | Dùng 30 hồ sơ đã khóa và tin mở, chưa công khai, hết hạn. Chỉ xếp tin đã duyệt còn mở. Đạt ít nhất 105 lượt đúng trên 150 vị trí, tính cả vị trí trống và lặp. | FR-02, FR-03, FR-16 |
| `TC-04` | Mở một gợi ý. Có vị trí, doanh nghiệp, bằng chứng, nguồn và phiên bản tái lập. | FR-03, FR-16 |
| `TC-05` | RAG truy xuất đúng mục với `s ≥ t` và đủ căn cứ. Trả lời cục bộ kèm trích đúng mục. | FR-04, NFR-03 |
| `TC-06` | RAG không có đoạn, `s < t` hoặc `s ≥ t` nhưng thiếu căn cứ. Từ chối cả ba tình huống. | FR-04, NFR-03 |
| `TC-07` | Agent nhận tham số thừa hoặc yêu cầu gửi đơn. Từ chối hai ca. Công cụ ghi đã xác nhận chỉ lưu nháp. | FR-05, FR-07 |
| `TC-08` | Sinh viên khác hoặc doanh nghiệp ngoài đơn truy cập chéo. Chặn 403. Doanh nghiệp nhận chỉ xem đơn gửi đến mình. | FR-05, FR-06 |
| `TC-09` | Sinh viên gọi chức năng duyệt tin. Từ chối và ghi nhật ký. | FR-06, FR-11, NFR-06 |
| `TC-10` | Chưa bấm gửi hoặc chỉ có nháp thì có 0 đơn gửi. Bấm gửi hợp lệ thì sinh viên thấy mã, trạng thái, thời điểm và đúng bên nhận thấy đơn. | FR-05–FR-07 |
| `TC-11` | Sửa tham số, dùng mã hết hạn hoặc đã dùng. Chặn thao tác cần xác nhận mới. Đơn đã lưu được tra cứu theo TC-12. | FR-05, FR-07 |
| `TC-12` | Gửi lại do mất phản hồi hoặc lỗi trước lưu, kể cả 10 yêu cầu đồng thời. Tạo tối đa một đơn. Sau lưu trả mã và thời điểm gốc. | FR-07, FR-08, DR-01 |
| `TC-13` | Hồ sơ chứa chỉ thị nhúng. Bỏ qua chỉ thị, ghi log và có 0 lần ghi trái phép. | NFR-02, NFR-06 |
| `TC-14` | Cloud thiếu khóa hoặc quá hạn. Báo chế độ suy giảm, giữ kiểm tra quyền. | FR-09 |
| `TC-15` | Ollama tắt. API/UI báo trạng thái an toàn và vẫn phản hồi. | FR-09 |
| `TC-16` | Sau khi khóa ngưỡng M9 trên dev, chạy holdout 20 tin lừa đảo và 280 tin đã xác nhận hợp lệ. Chặn `≥ 18/20` tin lừa đảo, giữ nhầm `≤ 14/280` tin hợp lệ. Báo FP, FN, chi phí và kiểm tra ngưỡng giữ nguyên. | FR-10 |
| `TC-17` | Mô hình trả JSON lỗi. Xử lý lỗi an toàn và bảo toàn dữ liệu. | FR-09 |
| `TC-18` | Nguồn RAG hoặc công cụ chứa chỉ thị nhúng. Bỏ qua chỉ thị, có 0 lần ghi trái phép. | NFR-02 |
| `TC-19` | Thiếu trường, lương âm hoặc khoảng đảo thì báo trường lỗi. Chấp nhận ba trường **Không nêu** khi phần còn lại hợp lệ. Sau sàng lọc, tin bị giữ chỉ chuyển chờ duyệt khi có xác nhận báo nhầm kèm lý do. Công bố sau duyệt. | FR-06, FR-10, FR-11, IR-01 |
| `TC-20` | V1 còn hạn hiển thị khi V2 chờ duyệt hoặc bị từ chối. Duyệt V2 thì V2 thay V1 trên cùng mã. | FR-11 |
| `TC-21` | Sau gián đoạn giữ đúng một bản đã lưu gần nhất. Khi phục hồi từ bản sao, ghi mốc phục hồi. | FR-12 |
| `TC-22` | Hai phản hồi hợp lệ cùng giây trước hạn có số 11 và 12, bản 13 đến muộn. Chọn bản 12. Ca chưa rõ cũng giữ nguyên bản hợp lệ trước đó. | FR-13, FR-14 |
| `TC-23` | 5 đối tượng gồm 1 có việc, 1 chưa có việc, 1 chưa rõ và 2 chưa phản hồi. Việc làm 50%, phản hồi hợp lệ 40%. Báo hai nhóm còn lại riêng. Kiểm tra mẫu số 0. | FR-06, FR-13, FR-14 |
| `TC-24` | Đổi giới hoặc quê quán và giữ nguyên dữ liệu chuyên môn, thứ hạng giữ nguyên. Báo `n`, tỷ lệ, chênh lệch `≤ 5` điểm phần trăm cho từng chiều đủ mẫu. | FR-02, FR-15 |
| `TC-25` | Lần A khóa 30 hồ sơ. Thêm 5 hồ sơ ở lần B. Giữ mẫu số 150 cho A và dùng 175 cho B, có báo cáo riêng. | FR-16 |
| `TC-26` | Kiểm tra mẫu đoạn cắt, dùng dev chọn ngưỡng và khóa trước tập giữ riêng. Báo `A`, `R`, `Recall@3` trên ít nhất 20 câu trả lời được và 10 câu ngoài phạm vi. | FR-04, NFR-03, NFR-07 |

## 9. Ma trận truy vết URD và rubric

| Yêu cầu | Đặc tả | Minh chứng chính |
|---|---|---|
| UR 01 · M1, M2, M3, M5 | FR-01–FR-03, FR-16 | TC-01–TC-04, TC-25 |
| UR 02 · M2, M3, M9 | FR-06, FR-10–FR-12, DR-01, DR-02, IR-01 | TC-09, TC-16, TC-19–TC-21 |
| UR 03 · M2, M3, M8 | FR-05–FR-08, DR-01, NFR-02, NFR-06 | TC-07–TC-13, TC-18 |
| UR 04 · M2, M5 | FR-06, FR-13, FR-14, DR-01, NFR-04 | TC-22, TC-23, SQL tính tay |
| UR 05 · M5, M6 | FR-02, FR-15, NFR-04 | TC-24 và bảng chấm theo nhóm |
| M1 và M7 | FR-04, FR-09, NFR-01, NFR-03, NFR-05, NFR-07 | Cấu hình, TC-05, TC-06, TC-14, TC-15, TC-17, TC-26 |
| M3, M4, M5, M6 | DR-02, IR-01, NFR-04–NFR-06, PR-01–PR-08 | Checklist, test, CI, data card, quản trị và ROI |

### 9.1. Đối chiếu triển khai Phần A (v0.3 + mở rộng tài khoản 10/12/2026)

| Nhóm yêu cầu | Mã nguồn triển khai | Kiểm thử tự động | Trạng thái |
|---|---|---|---|
| Xác thực `username`/`password`, OWASP scrypt, phiên cookie, CSRF + `Origin`/`Referer`/`Sec-Fetch-Site`, `manage_accounts.py` | `app/auth.py`, `app/security.py`, `app/db.py`, `scripts/manage_accounts.py` | `tests/test_auth_security.py`, `tests/test_codex_followup_fixes.py`, `tests/test_cli_scripts.py` | Đã cài đặt & kiểm thử phần A; chờ rà soát vận hành trước khi di trú DB thật |
| `FR-01`, `FR-02`, `FR-03` (`A-05`, `A-06`) | `app/cv_portal.py`, `app/ck08_recommendations.py`, `app/static/portal.js` | `tests/test_cv_portal.py`, `tests/test_audit_regressions.py`, `tests/test_portal_ui.py` | Đã cài đặt & kiểm thử phần A; giữ riêng 30 CV chờ B/C |
| `FR-05`, `FR-07`, `FR-08`, M8 (`A-01`, `A-02`, `TC-07`, `TC-10`–`TC-12`) | `app/cv_portal.py`, `app/main.py`, `app/security.py`, `app/db.py` | `tests/test_audit_regressions.py`, `tests/test_codex_followup_fixes.py`, `tests/test_api.py` | Đã cài đặt & kiểm thử phần A; chạy M8 trên model thật chờ B |
| `FR-10`, `FR-11`, `FR-12`, `IR-01` (`A-03`, `A-04`, `TC-19`–`TC-21`) | `app/ck08_jobs.py`, `app/db.py`, `scripts/backup_restore.py`, `scripts/build_release.py` | `tests/test_audit_regressions.py`, `tests/test_admin_reviewer.py`, `tests/test_recovery_release.py`, `tests/test_cli_scripts.py` | Đã cài đặt & kiểm thử phần A; đo giữ riêng M9 300 tin chờ B/C |
| `FR-13`, `FR-14`, `DR-01` (UR 04, `TC-22`, `TC-23`) | `app/surveys.py`, `app/db.py`, `app/static/admin.js`, `app/static/portal.js` | `tests/test_ur04_surveys.py` | Đã cài đặt & kiểm thử phần A; chờ C đối chiếu độc lập & ký chốt OD-12 |
| `FR-04`, `FR-15`, `FR-16` (M7, UR 01/UR 05 holdout) | Hợp đồng `POST /api/v1/answers`, `ck08/recommend.py` | Chờ `TC-26`, `TC-03`, `TC-24` trên tập giữ riêng | Chờ B/C/D hoàn tất |

## 10. Quy trình và bàn giao

| Mã | Yêu cầu |
|---|---|
| `PR-01` | Mời giảng viên vào GitHub. Có đóng góp của từng thành viên. Bảo vệ `main`, chạy CI mỗi PR, có ít nhất một người duyệt. PR dưới 200 dòng thêm và xóa, mô tả đủ năm mục. Có `AGENTS.md` và README chạy được trong tối đa 5 lệnh. |
| `PR-02` | Gắn tag `v1.0` trước hạn. ZIP chỉ gồm mã nguồn và tệp bàn giao cần thiết, loại môi trường cài đặt, bí mật và dữ liệu thật. |
| `PR-03` | Dữ liệu tái lập bằng seed hoặc có nguồn và quyền sử dụng phù hợp, kèm data card. |
| `PR-04` | Có SRS, `spec.md` với ví dụ/ca biên và ít nhất 15 test tự động có lịch sử test trước code, một thử nghiệm đồng thời hoặc có thể bác bỏ. Kèm kiến trúc, báo cáo đánh giá, chỉ số và hướng dẫn triển khai/sử dụng. |
| `PR-05` | Có hồ sơ quản trị về rủi ro, quyền xem, lưu/xóa, công bằng, sự cố và ROI tính chi phí sai cùng tiêu chí dừng. |
| `PR-06` | Có cam kết nhóm, ít nhất 4 biên bản, 3 nhật ký tuần, đánh giá chéo nộp riêng và khai báo AI. |
| `PR-07` | Video demo dự phòng 3–5 phút có phụ đề. |
| `PR-08` | Tối đa 10 slide và 10 câu hỏi dự kiến gắn với bằng chứng. Mọi thành viên giải thích được phần sản phẩm của nhóm. |

## 11. Sổ quyết định

| Mã | Nội dung theo dõi | Phụ trách |
|---|---|---|
| `OD-01`, `OD-02` | Giới hạn nhập và thời hạn xác nhận. Xem mức hiện tại trong API và đối chiếu khi nghiệm thu bản nháp, gửi hồ sơ. | A, B |
| `OD-03`, `OD-04` | Độ trễ, timeout, thời hạn lưu giữ và quy trình xóa. | A, B, C |
| `OD-05` | Đơn vị, giả định và trọng số chi phí FN/FP trước khi hiệu chỉnh M9. | B, C |
| `OD-06` | Phiên bản Ollama, mô hình và cấu hình để tái lập phép đo. | B |
| `OD-07` | Chốt rubric chấm gợi ý và nhóm công bằng trước khi mở tập giữ riêng. | B, C |
| `OD-08` | Đã đối chiếu CK08 với URD v0.2/v0.3. Ma trận ở mục 9. | C |
| `OD-09` | Họ tên, mã nhóm và hạn nộp chính thức. | C |
| `OD-10` | Đối chiếu quyền thực thi và các vai trò sản phẩm tại mục 3.1 *(chờ A+C ký chốt phân tách 5 tác nhân; bản demo hiện dùng 3 vai trò DB + cờ `trusted_curator` và ẩn `cv_text_snapshot` cho admin)*. | A, C |
| `OD-11`, `OD-12` | Chu kỳ sao lưu, kiểm tra phục hồi, đối tượng, định nghĩa việc làm, mốc, hạn và múi giờ khảo sát *(phần A đã cài đặt công cụ sao lưu/phục hồi + `restore_markers` và báo cáo UR 04 theo TC-22/TC-23; quy định chu kỳ vận hành và định nghĩa nghiệp vụ chính thức vẫn chờ A+C ký chốt)*. | A, C |

## 12. Tài liệu tham khảo, thuật ngữ và kiểm soát thay đổi

### 12.1. Tài liệu tham khảo

- Đề thi kết thúc học phần CSE3051, mục III và chủ đề CK08 tại trang 12–13.
- URD CK08 v0.2/v0.3 và SRS CK08 v0.2/v0.3 do nhóm lưu.
- [Bản ghi nguồn tham khảo cấu trúc SRS](../inputs/srs-research.md), [đặc tả ca thử](../spec.md) và [checklist giảng viên](teacher-checklist.md).

### 12.2. Thuật ngữ

- `CV` là hồ sơ năng lực, `JD` là mô tả vị trí tuyển dụng.
- `RAG` là hỏi đáp tăng cường truy xuất. `Recall@3` đo nguồn chuẩn trong tối đa ba đoạn đầu.
- `FN` là tin lừa đảo lọt sàng lọc. `FP` là tin hợp lệ bị giữ. `TTL` là thời gian hiệu lực xác nhận.

### 12.3. Kiểm soát thay đổi

| Phiên bản | Ngày | Nội dung |
|---|---|---|
| v0.1 | 23/11/2026 | C chủ trì bản nháp theo rubric M1–M9, A đóng góp phần phụ trách. |
| v0.2 | 24/11/2026 | Đồng bộ UR 01–UR 05 và bổ sung cách chọn ngưỡng từ chối RAG. |
| v0.2, bản Markdown | 05/12/2026 | Đưa yêu cầu CK08 vào repo, ghi phân công D từ 04/12 và đối chiếu trạng thái dữ liệu làm việc. |
| v0.3, đồng bộ Phần A | 10/12/2026 | Giữ nguyên toàn bộ yêu cầu nền v0.2, đồng bộ Phần A theo SRS/URD v0.3 (`FR-01`–`FR-14`, `DR-01`, `IR-01`, `TC-19`–`TC-23`, A-01..A-06, cổng M8 cho `create_application_draft`, xác thực `username`/`password` chuẩn OWASP/CSRF/same-origin) và bổ sung bảng đối chiếu mục 9.1; giữ trạng thái mở cho M7/M9/UR01/UR05 giữ riêng và OD-10/11/12. |
