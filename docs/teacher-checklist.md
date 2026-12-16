# Checklist nghiệm thu và bàn giao CK08

Cập nhật ngày 10/12/2026. Mục đã đánh dấu có bằng chứng cho phạm vi ghi trên dòng. Trạng thái nghiệm thu từng thành phần được theo dõi ở mục 2 và phần bổ sung phần A ở mục 5. Dùng [SRS](srs.md) để xem điều kiện đạt, [kế hoạch nhóm](team-plan.md) để xem người phụ trách và thứ tự công việc.

## 1. Theo dõi việc tích hợp và nghiệm thu

### Web, API và Top 5

- [x] **B** bàn giao ba kết quả mẫu gồm có gợi ý kèm lý do, không có tin đạt ngưỡng và có tin nhưng thiếu căn cứ giải thích.
- [x] **A** nối ba ca mẫu với [API](api.md) và giao diện có đăng nhập. Bản thử đó có 69 test local; thử luồng trên Chrome và có commit test trước triển khai tại `d2bc7de`.
- [x] **A + B** chốt JSON phiên bản JD, bao gồm lương, phụ cấp và kinh nghiệm. **A** nối BGE-M3 với web trên tin mẫu, kiểm tra nộp JD theo phiên bản và trạng thái chờ sàng lọc. Mốc kiểm local của lát này là 77 test.
- [x] **B + C** đối chiếu lọc điều kiện bắt buộc trên bộ dev cũ. Gợi ý sai giảm từ 16 xuống 13, số gợi ý đúng giữ ở 3/50 theo cách tính UR01. C đã bổ sung nhãn cho cặp mới `SV06 × TIN-20`. Xem [đánh giá](evaluation.md).
- [x] Có bản tối ưu 200 JD và 62 CV phục vụ thử nghiệm. Bộ CV chia 30 dev, 30 giữ riêng và 2 ca thiếu dữ liệu. [Data card](data-card.md) ghi nguồn và điều kiện sử dụng.
- [x] **A** đối chiếu bộ 320 JD và chuẩn bị danh mục 277 tin cho B chạy ngoại tuyến với 30 CV dev. Đã kiểm hợp đồng dữ liệu qua bộ nhúng giả lập. Mục đo Top 5 trên Ollama vẫn theo dõi riêng.
- [x] **A** chuẩn bị biến thể cùng 277 JD có thêm mô tả công việc để B đối chiếu trên dev. Mã, phiên bản, danh mục và mốc `as_of` của hai bản khớp nhau.
- [x] **A** nhập thử 5 JD mô phỏng qua API trên SQLite tạm. Cả 5 trả `201`, phiên bản 1, `pending_screening`, `published=false`. Đã kiểm gợi ý chỉ nhận phiên bản đã duyệt và còn hạn. Có mẫu JSON và danh mục thử nhỏ cho B. Xem [đánh giá](evaluation.md).
- [ ] **A** chuẩn hóa phần còn lại của danh mục và nối luồng chuyên viên duyệt theo phiên bản để thử qua web *(10/12: luồng duyệt/từ chối/gỡ tin/`needs_info` theo phiên bản trên web và API đã cài đặt & kiểm thử tại `tests/test_admin_reviewer.py`, `tests/test_audit_regressions.py`; phần chuẩn hóa toàn bộ danh mục còn lại vẫn theo dõi mở)*.
- [ ] **A + B** chạy giải thích bằng Qwen trên web. Lưu nguồn, kết quả khi thiếu căn cứ, cấu hình và ca lỗi Ollama.
- [ ] **B + C** chấm bổ sung 3 cặp mới của SV48, kiểm miền quét và đồng bộ danh mục 277 JD trước khi khóa ngưỡng. Chạy cùng cấu hình trên 30 CV giữ riêng để đo UR01/UR05. Bảng dev hiện có 49/150 tại 0,65, chưa có số đo nghiệm thu.
- [x] **A** kiểm `SV01`, `SV09` qua API cho TC-02. Cả hai trả `profile_incomplete` và đúng nhóm thông tin còn thiếu.
- [x] **A** kiểm Chrome cho `SV01`, `SV09`. Web báo đúng từng nhóm thiếu. Trên SQLite tạm, web chỉ hiện JD đã duyệt còn hạn, giữ hạng khi thiếu căn cứ và báo thử lại khi nhúng không sẵn sàng. Xem [đánh giá](evaluation.md).
- [x] **A** sửa mất khóa `null` của `education` khi chuyển hồ sơ sang B. Ca học tập hợp lệ trả 200; metadata sai vẫn trả 422. Có regression đọc lại lượt đã lưu.
- [x] **A** nhận bước kiểm ngữ nghĩa giải thích của B. Test giả lập kiểm chấp nhận, từ chối, schema sai và timeout; điểm và hạng giữ nguyên. Chưa tính là đã chạy Qwen thật trên web.
- [x] **A** cập nhật bảng dev 07–08/12 và hợp đồng chỉ số. 0,65 vẫn là ứng viên chưa khóa, chưa có số đo giữ riêng. Xem [đánh giá](evaluation.md).

### M7 — Hỏi đáp có nguồn

- [ ] **D + B** chạy 5 câu thử, gồm câu có đáp án kèm mục nguồn và câu ngoài phạm vi.
- [ ] **D** hoàn thiện tập dev và giữ riêng ít nhất 20 câu trả lời được cùng 10 câu ngoài phạm vi. **C + D** đối chiếu đáp án, mục nguồn và nhãn ngoài phạm vi. **B** đo dev và khóa ngưỡng từ chối.
- [ ] **D + B** chạy TC-26 trên tập giữ riêng, lưu `Recall@3`, câu trả lời, nguồn/trích dẫn, từ chối và các ca sai.

### M9 — Sàng lọc tin tuyển dụng

- [ ] **C** xác minh nhãn và nguồn. File tối ưu có 14 ca mô phỏng mang nhãn lừa đảo và 26 ca cùng nhãn được ghi là đã đối chiếu nguồn. Ca chỉ có dấu hiệu để trạng thái **Cần rà thêm** trong bảng rà soát.
- [ ] **B + C** chốt tập dev mô phỏng riêng, chi phí FN/FP và ngưỡng. Kiểm tra mã, thứ tự dòng, nhãn và nhật ký không đi vào dữ liệu chấm. **A + B** nối bộ chấm đúng mã/phiên bản và lưu trạng thái chuyển tiếp.
- [ ] **B + C** chạy TC-16 trên tập mô phỏng giữ riêng gồm 20 tin lừa đảo và 280 tin hợp lệ đã xác nhận nhãn. Mốc đạt là giữ đúng ít nhất 18/20, giữ nhầm tối đa 14/280. Lưu FN/FP và chi phí.

### Nghiệp vụ còn chờ theo SRS

- [x] **A** hoàn thiện lưu nháp tin (`job_drafts`), duyệt/từ chối/`needs_info` kèm cổng sàng lọc M9 và lý do bắt buộc cho `held_for_review`/`needs_info`, thay phiên bản công bố & gỡ tin không phục hồi bản cũ (`job_publications`), sao lưu và phục hồi có dấu mốc `restore_markers` (TC-19–TC-21; bằng chứng: `tests/test_audit_regressions.py`, `tests/test_admin_reviewer.py`, `tests/test_recovery_release.py`, `tests/test_cli_scripts.py`). *(OD-11 chu kỳ vận hành vẫn chờ chốt ở mục 5.)*
- [ ] **A + C** đối chiếu quyền thực thi theo OD-10. Demo hiện có sinh viên, reviewer (phân biệt `trusted_curator` cho nguồn quy chế) và admin (ẩn `cv_text_snapshot` ở danh sách đơn). SRS tách thêm quyền chuyên viên quan hệ doanh nghiệp và lãnh đạo — chờ C+A ký chốt.
- [x] **A** tách nháp do agent/sinh viên tạo (`application_drafts`, công cụ `create_application_draft` có cổng xác nhận M8 `/api/v1/application-drafts/confirmations`) khỏi lượt gửi chính thức của sinh viên (`POST /api/v1/jobs/{job_id}/confirmations` + `/apply`), đảm bảo một đơn/tin gốc và gửi lại cùng mã trả mã & thời điểm đơn gốc (TC-07, TC-10–TC-12; bằng chứng: `tests/test_audit_regressions.py`, `tests/test_codex_followup_fixes.py`).
- [ ] **A + C** hoàn tất luồng khảo sát theo đợt UR 04 và chốt OD-12: phần A đã cài đặt và kiểm thử tự động chọn phản hồi hợp lệ mới nhất, mẫu số 0 `"Chưa đủ dữ liệu"`, xuất CSV ẩn danh (`app/surveys.py`, `tests/test_ur04_surveys.py`, `TC-22–TC-23`); còn chờ C đối chiếu độc lập bảng tính tay và ký chốt OD-12 (định nghĩa việc làm, mốc, múi giờ).

## 2. Đối chiếu rubric

| Mục | Yêu cầu chính | Phụ trách | Bằng chứng cần chốt |
|---|---|---|---|
| **M1** | Ollama cục bộ, prompt bốn phần, nhiệt độ có lý do, lỗi/tắt an toàn | B, A | BGE-M3 chạy trên tin mẫu; phần A có `app/local_ai.py` và kiểm chứng trích đoạn CV trên văn bản gốc (`A-06`). Lưu lần chạy mô hình sinh và đối chiếu prompt, cấu hình, lỗi và phản hồi web. |
| **M2** | Web UI, `/docs`, ràng buộc SQLite, HTTP đúng, CORS theo danh sách | A | Có API, UI 3 vai trò (`portal.js`, `reviewer.js`, `admin.js`), xác thực `username`/`password` + CSRF + same-origin và ràng buộc SQLite (`job_publications`, `idx_job_apps_active_unique`, `survey_*`). Kiểm lại trên bản dự kiến phát hành, lưu màn hình và kết quả test. |
| **M3** | Ví dụ và ca biên trong spec, ít nhất 15 test trước code, thử nghiệm đồng thời hoặc metamorphic | A, C | 40 ca thu thập tại `186bd43` trước app. Các gói sau bổ sung ca 10 yêu cầu đồng thời, hồi quy A-01..A-06, UR 04, bảo mật auth/CSRF/M8 và CLI scripts. Rà [bằng chứng](evidence/test-first.md) và [đánh giá](evaluation.md) theo commit. |
| **M4** | GitHub chung, CI trên PR, bảo vệ `main`, PR dưới 200 dòng đủ 5 mục, `AGENTS.md` | A, B, C, D | Có workflow và cổng kích thước trong repo, có ghi nhận kiểm tra bảo vệ nhánh. Chốt PR của từng phần, trạng thái CI và quyền xem của giảng viên. |
| **M5** | Dữ liệu tái lập, bốn kiểm tra chất lượng, data card, hợp đồng chỉ số, đối chiếu SQL, biểu đồ từ 0 | A, C | Có seed mẫu 2 CV/2 JD (`--demo`), `app.data_quality` và báo cáo SQL UR 04 có biểu đồ `y_origin=0`. C xác nhận đối chiếu SQL; A/C ghi nguồn và cấu hình tái lập cho tập đánh giá. Xem [data card](data-card.md), [chỉ số](metrics.md). |
| **M6** | Hồ sơ quản trị và ROI theo mẫu, chi phí lỗi và điều kiện dừng | C | C rà [hồ sơ quản trị](ho_so_quan_tri.md), [ROI](roi.md) và xác nhận nguồn giả định, số đo thực. |
| **M7** | RAG có trích dẫn, đo ngưỡng từ chối, `Recall@k` trên ít nhất 20 câu vàng | B, D | Thực hiện checklist M7 ở mục 1, lưu báo cáo web và ca lỗi. |
| **M8** | Quyền theo hậu quả, xác nhận ghi trong code, tham số tối giản, log, ít nhất 10 tác vụ thử và 0 ghi trái phép trong tập chạy | A, B | Cổng xác nhận ghi trong code đã phủ cả `create_application`, `apply_catalog_job` và `create_application_draft` (`tests/test_codex_followup_fixes.py`, `tests/test_audit_regressions.py`). Cần bằng chứng đầy đủ cho tập ≥10 tác vụ agent thực tế và kết quả log tương ứng. |
| **M9** | Chọn ngưỡng theo chi phí lỗi trên dev, khóa trước khi đo bộ giữ riêng | B, C, A | Cổng sàng lọc backend đã cài đặt (`A-04`). Thực hiện checklist M9 ở mục 1, ghi cấu hình và số đo TC-16. |
| **M10** | Ngoài phạm vi mô-đun đã chọn. Video demo dự phòng vẫn thuộc hồ sơ bàn giao. | A, B, C, D | Kiểm mục 7 của bảng bàn giao dưới đây. |

## 3. Tám nhóm bàn giao

| Mục | Yêu cầu | Phụ trách | Trạng thái ngày 10/12 |
|---|---|---|---|
| **1. GitHub và đóng góp** | Repo chung, mời giảng viên, đóng góp thật từ cả nhóm, README chạy trên máy sạch trong tối đa 5 lệnh | A + cả nhóm | Có repo và README (≤5 lệnh). Cần xác nhận quyền giảng viên, lịch sử đóng góp và lần chạy máy sạch. |
| **2. Phát hành và ZIP** | Tag `v1.0`, ZIP mã nguồn sạch, loại môi trường cục bộ, dữ liệu cá nhân, bí mật và thư mục phụ thuộc | A | Đã có script đóng gói cục bộ `scripts/build_release.py` (`v1.0.0-rc.1`, kiểm thử tại `tests/test_recovery_release.py`, `tests/test_cli_scripts.py`). Tag `v1.0` chính thức chờ bản đã được cả nhóm nghiệm thu. |
| **3. Dữ liệu và data card** | Script sinh kèm seed hoặc dữ liệu có nguồn/giấy phép phù hợp, dữ liệu đánh giá có phiên bản và nguồn | A, B, C, D | Có seed và bản dữ liệu thử. Cần chốt tập đánh giá và bộ mô phỏng TC-16 đủ quy mô. |
| **4. Tài liệu kỹ thuật** | SRS, đặc tả ví dụ/biên, kiến trúc, API, đánh giá, chỉ số và hướng dẫn chạy/sử dụng | C, A, B, D | Tài liệu nằm trong repo, đã đồng bộ phần A theo SRS v0.3. Gắn bằng chứng kiểm thử cuối cùng theo phiên bản bàn giao. |
| **5. Quản trị và ROI** | Hồ sơ quản trị, ROI theo mẫu giảng viên, chi phí lỗi và tiêu chí dừng | C | Chờ C duyệt nội dung và số đo sử dụng. |
| **6. Hồ sơ nhóm** | Cam kết nhóm, ít nhất 4 biên bản, 3 nhật ký tuần, đánh giá chéo nộp riêng | C + cả nhóm | Theo dõi tại [hướng dẫn hồ sơ](team-records.md). Chỉ tính hồ sơ có bằng chứng thật. |
| **7. Video dự phòng** | Demo 3–5 phút, có phụ đề | C + cả nhóm | Chờ bản quay được cả nhóm duyệt. |
| **8. Bảo vệ đồ án** | Tối đa 10 slide, 10 câu hỏi dự kiến gắn bằng chứng, ai cũng giải thích được dự án | C + cả nhóm | Có danh sách câu hỏi dự kiến. Chờ slide và tập dượt. |

A và C đối chiếu hướng dẫn nộp chính thức, mã nhóm, thông tin giảng viên, hạn nộp và mẫu đính kèm khi tổng hợp bộ bàn giao.

## 4. Giao diện phần A — cập nhật 09/12/2026

- [x] A: nạp PDF hoặc dán CV, tự điền hồ sơ và tự gọi gợi ý khi đủ thông tin; phần sửa bốn trường gập mặc định.
- [x] A: sửa CV/thay PDF theo phiên bản; báo xung đột 409, giữ lựa chọn khi đổi CV và chặn phản hồi cũ sau đăng xuất.
- [x] A: danh mục tin thật đã duyệt/còn hạn, chi tiết đúng mã/phiên bản; giữ riêng luồng ứng tuyển thử có xác nhận.
- [x] A: duyệt desktop/mobile; 109 test và 27 kiểm tra trình duyệt đạt. Báo cáo: `D:/AI/outputs/CK08_Portal_redesign_2026-12-09/RESULT.md`.
- [x] A: tinh gọn Trang chủ 1/3 + 2/3, gom tải/sửa/thay PDF về `#ho-so`, sửa trích xuất mục dài có giới hạn nguyên văn + `qwen2.5:3b` (chỉ trích xuất CV), gỡ toàn bộ UI/dữ liệu mẫu mặc định (`--demo` opt-in), chạy bản sao DB sạch không dữ liệu mẫu (`111` test, `14` kiểm tra Chromium đạt; duyệt độc lập bởi Codex đang `REVIEW_PENDING`). Báo cáo: `D:/AI/outputs/CK08_Portal_profile_2026-12-09/RESULT.md`.
- [ ] A + B: chạy lại các luồng gợi ý/hỏi đáp với Ollama thật và ghi bằng chứng; kiểm tra giao diện dùng phản hồi mô phỏng chưa chứng minh chất lượng AI.
- [ ] C + B + D: hoàn tất các phép đo và tập giữ riêng theo checklist hiện hành; chưa đánh dấu đạt từ kết quả redesign.

## 5. Hoàn thiện Phần A theo SRS v0.3 và mở rộng tài khoản — cập nhật 10/12/2026

- [x] **A (Xác thực & bảo mật):** đăng ký/đăng nhập `username`/`password` (scrypt đạt chuẩn OWASP, chỉ cho tự đăng ký `student`/`reviewer`, không cho tự đăng ký `admin`), phiên cookie `HttpOnly`/`SameSite=Lax`, bảo vệ `X-CSRF-Token` + kiểm tra chặt `Origin`/`Referer`/`Sec-Fetch-Site`, đổi mật khẩu xoay vòng phiên, giới hạn tần suất và CLI tương tác `scripts/manage_accounts.py` (`tests/test_auth_security.py`, `tests/test_codex_followup_fixes.py`, `tests/test_cli_scripts.py`).
- [x] **A (Khắc phục A-01..A-06 & cổng M8):** xác nhận gửi đơn ràng buộc phiên + phiên bản CV/JD (`A-01`), một đơn hoạt động/tin gốc + retry idempotent + đồng thời (`A-02`), bảng `job_publications` không phục hồi bản cũ khi gỡ tin (`A-03`), cổng sàng lọc M9 + lý do bắt buộc cho `held_for_review`/`needs_info` (`A-04`), hiển thị rõ độ tương đồng văn bản và trạng thái giải thích (`A-05`), kiểm chứng trích đoạn CV nguyên văn trên `cv.text` gốc (`A-06`), và cổng xác nhận M8 `/api/v1/application-drafts/confirmations` cho công cụ agent `create_application_draft` (`tests/test_audit_regressions.py`, `tests/test_codex_followup_fixes.py`, `tests/test_admin_reviewer.py`).
- [x] **A (UR 04 & Phục hồi/Đóng gói):** API + UI khảo sát việc làm theo đợt (`app/surveys.py`, `tests/test_ur04_surveys.py`) và CLI sao lưu/phục hồi/đóng gói cục bộ (`scripts/backup_restore.py`, `scripts/build_release.py`, `tests/test_recovery_release.py`, `tests/test_cli_scripts.py`).
- [ ] **A (Rà soát & vận hành thật):** hoàn tất rà soát độc lập trước khi hợp nhất nhánh chính hoặc chạy di trú tài khoản trên CSDL thật.
- [ ] **B + C + D (Phép đo giữ riêng & quyết định mở):** hoàn tất tập giữ riêng M7 (`TC-26`), M9 (`TC-16`), UR 01/UR 05 (`TC-03`/`TC-24`), và ký chốt `OD-10`, `OD-11`, `OD-12` cùng ngưỡng gợi ý nghiệm thu cuối cùng.

## Cập nhật tích hợp ngày 11/12/2026
- [x] Hợp nhất mã nhánh web/API và nhánh Ollama trong bản tích hợp; giữ lịch sử nguồn.
- [x] Nhập checkpoint phân loại tin và adapter/tokenizer LoRA có mã băm.
- [x] Nối bộ lọc tiếng Việt với khai báo phí/phụ cấp của API; giữ model_id và dấu hiệu để kiểm duyệt.
- [x] Nối hỏi đáp đa nguồn với kiểm chứng lần hai và kiểm tra trích dẫn gốc.
- [x] Đồng bộ URD/SRS v0.4, bản Word và Markdown; bỏ phân công cá nhân khỏi đặc tả sản phẩm.
- [ ] Kiểm chứng suy luận LoRA thật khi đủ mô hình nền và môi trường; nhận mã tái hiện Qwen strict nếu cần dùng cấu hình đó.
- [x] **A (Hội thoại Hỏi đáp & đo token):** giao diện hỏi đáp đa lượt lưu trong RAM trang (`app/static/qa-chat.js`, `portal.js`, `index.html`, `portal.css`), có Xóa/Sao chép hội thoại, xóa sạch khi đổi phiên/mật khẩu, hạch toán trung thực `token_usage.source` (`ollama|estimated|none`) và kiểm thử đơn vị Python/Node (`tests/test_prompts_guard_tokens.py`, `tests/test_chat_ui.js`); chi tiết bàn giao cho B ở [chat-token-handoff.md](chat-token-handoff.md).
- [ ] **A + B:** kiểm chứng end-to-end 100 câu hỏi Hỏi đáp trên Ollama thật (chưa chạy; chưa đạt mốc 100/100).
- [ ] Hoàn tất nhãn mới/đổi nội dung và nghiệm thu độc lập theo SRS.
- [ ] Hợp nhất vào main khi đủ CI và phê duyệt (gồm xử lý cổng PR #3 <200 dòng và tệp nhị phân bởi Codex); chưa xóa các nhánh chưa được đưa vào main.
