# Đặc tả thực thi CK08

Cập nhật ngày 10/12/2026 theo [SRS v0.3 CK08](docs/srs.md) và yêu cầu mở rộng tài khoản người dùng phê duyệt ngày 10/12/2026. Bảng đầu giữ nguyên các ca nền của phần A đã có test. Bảng tiếp theo ghi luồng CK08, bảng ánh xạ đồng bộ v0.3 (gồm A-01..A-06, xác thực mật khẩu/CSRF/Origin, cổng xác nhận M8 cho `create_application_draft`, UR 04 và sao lưu/phục hồi), và bảng cuối giữ nguyên toàn bộ điều kiện nghiệm thu trên dữ liệu mở rộng và số đo mô hình.

Giới hạn đang dùng gồm văn bản 1–20.000 ký tự, PDF có lớp chữ tối đa 2 MiB và 30 trang, mã xác nhận có hiệu lực 300 giây, phiên cookie có hiệu lực 8 giờ và khóa tài khoản demo có hiệu lực 7 ngày. Môi trường demo dùng dữ liệu mô phỏng.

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

Kiểm thử API dùng TestClient và SQLite tệp riêng theo ca. Thử nghiệm đồng thời dùng 10 luồng và cùng cơ sở dữ liệu. Bài chạy M8 với model và công cụ thật cần ghi riêng trong [đánh giá](docs/evaluation.md).

## Đồng bộ SRS v0.3 và mở rộng Phần A (10/12/2026)

Bảng ánh xạ yêu cầu → mã nguồn → kiểm thử tự động → bằng chứng cho các hạng mục phần A hoàn thiện theo SRS/URD v0.3 và yêu cầu tài khoản `username`/`password`:

| Hạng mục | Yêu cầu nguồn | Thành phần mã | Kiểm thử tự động & bằng chứng |
|---|---|---|---|
| Tài khoản `username`/`password`, chỉ đăng ký `student`/`reviewer`, scrypt chuẩn OWASP, phiên cookie `HttpOnly`/`SameSite=Lax`, CSRF + kiểm tra chặt `Origin`/`Referer`/`Sec-Fetch-Site`, giới hạn tần suất, đổi mật khẩu xoay vòng phiên, di trú giữ nguyên ID | Yêu cầu người dùng 10/12, FR-06, OD-10 | `app/auth.py`, `app/security.py`, `app/db.py`, `scripts/manage_accounts.py` | `tests/test_auth_security.py`, `tests/test_codex_followup_fixes.py`, `tests/test_cli_scripts.py` |
| Cổng xác nhận M8 cho công cụ agent `create_application_draft` | FR-05, M8, TC-07 | `POST /api/v1/application-drafts/confirmations`, `POST /api/v1/tools/execute`, `app/cv_portal.py`, `app/main.py`, `app/db.py` | `tests/test_codex_followup_fixes.py`, `tests/test_audit_regressions.py` (thiếu mã -> `409 CONFIRMATION_REQUIRED`, 0 dòng DB; sai/hết hạn/đổi phiên bản CV -> `409 INVALID_CONFIRMATION`; hợp lệ -> `200` chỉ tạo nháp `status='draft'`) |
| Xác nhận gửi đơn gắn phiên & phiên bản CV/JD (`A-01`) | FR-07, TC-10, TC-11 | `POST /api/v1/jobs/{job_id}/confirmations`, `POST /api/v1/jobs/{job_id}/apply` (`app/cv_portal.py`) | `tests/test_audit_regressions.py` |
| Một đơn hoạt động/tin gốc, retry idempotent & gửi đồng thời (`A-02`) | FR-08, DR-01, TC-12 | `idx_job_apps_active_unique`, `confirmations.result_json` (`app/db.py`, `app/cv_portal.py`) | `tests/test_audit_regressions.py` (retry cùng mã trả `200` với `replayed: true`, giữ nguyên `id`/`created_at`; gửi đơn mới trùng tin gốc trả `409 DUPLICATE_APPLICATION`) |
| Công bố và gỡ tin không tự phục hồi bản cũ (`A-03`) | FR-11, FR-12, TC-20 | `job_publications` trong `app/ck08_jobs.py` và `app/db.py` | `tests/test_audit_regressions.py`, `tests/test_admin_reviewer.py` |
| Cổng sàng lọc M9 bắt buộc & lý do duyệt cho `held_for_review`/`needs_info` (`A-04`) | FR-10, FR-11, TC-19 | `decide_job_version` (`app/ck08_jobs.py`): `409 SCREENING_REQUIRED`, `409 REASON_REQUIRED`, `409 INVALID_STATE_TRANSITION` | `tests/test_audit_regressions.py`, `tests/test_admin_reviewer.py` |
| Hiển thị độ tương đồng văn bản & 3 trạng thái giải thích (`A-05`) | FR-03, TC-04 | `showRec()` trong `app/static/portal.js` (`grounded`, `insufficient_evidence`, `unavailable`) | `tests/test_portal_ui.py` + kiểm tra Chromium |
| Kiểm chứng trích đoạn CV nguyên văn trên `cv.text` gốc (`A-06`) | FR-01, FR-02, lọc PII | `extract_with_ollama(..., original_text=cv["text"])` (`app/cv_portal.py`) | `tests/test_audit_regressions.py`, `tests/test_cv_portal.py` |
| Bản nháp đơn & bản nháp tin, nhập PDF nháp tin, lỗi 422 giữ nguyên nháp | FR-05, FR-11, IR-01, TC-19 | `application_drafts`, `job_drafts`, `/api/v1/job-drafts/*`, `/api/v1/application-drafts*` | `tests/test_audit_regressions.py` + `app/static/reviewer.js` |
| Khảo sát tình hình việc làm theo đợt UR 04 | FR-13, FR-14, DR-01, TC-22, TC-23 | `app/surveys.py` (`survey_rounds`, `survey_targets`, `survey_responses`), `admin.js`, `portal.js` | `tests/test_ur04_surveys.py` (đối chiếu tính tay TC-22/TC-23, mẫu số 0 -> `"Chưa đủ dữ liệu"`, xuất CSV ẩn danh) |
| Sao lưu/phục hồi xác minh SHA-256 + `restore_markers` & đóng gói cục bộ | FR-12, TC-21, OD-11, PR-02 | `scripts/backup_restore.py`, `scripts/build_release.py` | `tests/test_recovery_release.py`, `tests/test_cli_scripts.py` |

### Quyết định còn mở (không tự chốt thay B/C)

- **OD-10 (Phân quyền 5 tác nhân):** Bản demo ánh xạ 3 vai trò DB (`student`, `reviewer`, `admin`); tài khoản `reviewer` tự đăng ký có `trusted_curator=0` (chỉ quản lý tin/đơn của mình, không xuất bản `kind=source`), `admin` không đọc `cv_text_snapshot` trong `/api/v1/job-applications`. Tách riêng vai trò Chuyên viên / Lãnh đạo chờ C+A ký chốt.
- **OD-11 (Chu kỳ sao lưu/RPO/RTO):** Đã có `scripts/backup_restore.py` kiểm SHA-256, `integrity_check`, `foreign_key_check` và ghi `restore_markers`; chu kỳ vận hành chính thức chờ thống nhất.
- **OD-12 (UR 04):** Đã cài đặt đúng công thức TC-22/TC-23 (`received_at <= deadline_at`, `MAX(receipt_seq)`, bản `unknown`/muộn không ghi đè, mẫu số 0 trả `"Chưa đủ dữ liệu"`, tách `late_only_count`). Định nghĩa nghiệp vụ "có việc" và múi giờ chính thức chờ C+A ký chốt.
- **Ngưỡng gợi ý (`0.70` / `0.53` / `0.63` / `0.65`):** Mặc định mã nguồn là `0.70`; cờ `--threshold 0.53` chỉ dùng minh họa demo cục bộ; `0.63`/`0.65` là mốc so sánh dev chưa khóa. Ngưỡng nghiệm thu cuối chờ B+C chốt.

## Ca cần chạy trước nghiệm thu

| Ca SRS | Điều kiện và thao tác | Kết quả cần kiểm |
|---|---|---|
| TC-02 | Chạy hai CV mô phỏng thiếu dữ liệu theo data card. | Báo đúng nhóm còn thiếu và trả danh sách rỗng. |
| TC-03 · UR 01 | B khóa ngưỡng trên 30 CV dev. Sau đó chạy 30 CV giữ riêng với danh mục đã khóa. C chấm từng vị trí bằng yêu cầu JD và căn cứ CV. | Đúng ít nhất 105/150 vị trí. Ô trống và tin lặp tính sai. Tin được tính đúng phải còn hạn, đã duyệt và có căn cứ đúng theo SRS. |
| TC-24 · UR 05 | Dùng cùng 30 CV và kết quả TC-03, tính theo ngành và giới. Đổi giá trị giới hoặc quê quán trong fixture gọi hàm xếp hạng `ck08.recommend.recommend`, giữ nguyên phần chuyên môn. Thử riêng lớp HTTP bằng trường ngoài schema hoặc thông tin cá nhân có nhãn. | Chênh lệch trong mỗi chiều đủ mẫu tối đa 5 điểm phần trăm. Thứ tự gợi ý giữ nguyên trong phép đối chứng ở tầng xếp hạng, còn API trả 422 cho dữ liệu ngoài hợp đồng. |
| TC-07, TC-10–TC-12 · UR 03 | Agent xin tạo nháp (qua cổng xác nhận M8). Sinh viên tự gửi hồ sơ (qua xác nhận phiên/phiên bản), rồi gửi lại khi mất phản hồi sau lưu. | Agent chỉ lưu nháp sau khi có mã xác nhận hợp lệ. Sinh viên thấy đúng bên nhận, mã và thời điểm đơn. Gửi lại trả về mã và thời điểm gốc, chỉ có một đơn theo mã JD gốc. *(Đã có kiểm thử hồi quy phần A tại `tests/test_audit_regressions.py`, `tests/test_codex_followup_fixes.py`; bài chạy M8 trên model thật vẫn ghi riêng trong đánh giá.)* |
| TC-19–TC-21 · UR 02 | Nộp V2 khi V1 đang công khai và còn hạn, thử từ chối V2, duyệt một bản sửa hợp lệ, gỡ tin đang công bố và thử khôi phục từ bản sao lưu sau khởi động lại. | Giữ V1 khi bản sửa chờ hoặc bị từ chối. Chỉ một phiên bản hiệu lực sau duyệt; gỡ tin không phục hồi bản cũ; khôi phục đúng bản cuối đã xác nhận lưu và ghi `restore_markers`. *(Đã có kiểm thử hồi quy phần A tại `tests/test_audit_regressions.py`, `tests/test_recovery_release.py`.)* |
| TC-22, TC-23 · UR 04 | Gửi hai phản hồi hợp lệ cùng giây và một phản hồi muộn. Tính báo cáo từ 5 người gồm 1 có việc, 1 chưa có việc, 1 chưa rõ, 2 chưa phản hồi. | Dùng phản hồi hợp lệ có thứ tự lớn nhất. Tỷ lệ việc làm 1/2, tỷ lệ phản hồi hợp lệ 2/5. Mẫu số bằng 0 hiện “Chưa đủ dữ liệu”. *(Đã có kiểm thử tự động phần A tại `tests/test_ur04_surveys.py`; chờ C xác nhận độc lập và chốt OD-12.)* |
| TC-16 · M9 | B/C chốt chi phí hai loại sai, khóa ngưỡng trên dev và chạy 300 tin giữ riêng. | Giữ ít nhất 18/20 tin lừa đảo mô phỏng để rà. Giữ nhầm tối đa 14/280 tin hợp lệ. Báo FP, FN và chi phí. |
| TC-26 · M7 | D giữ riêng ít nhất 20 câu trả lời được và 10 câu ngoài phạm vi. B khóa ngưỡng từ chối trên dev rồi chạy cùng D. | Lưu Recall@3, nguồn được truy xuất, câu trả lời, trích dẫn, lý do từ chối và các ca lỗi. |

Điều kiện bắt buộc dùng làm phép thử dev cần có căn cứ trong nội dung JD. Khi thiếu thông tin từ CV, ghi trạng thái cần xác minh. Điều kiện ưu tiên dùng để nhận xét mức phù hợp. Kết quả M9 và kết quả khớp CV–JD được đo riêng.
