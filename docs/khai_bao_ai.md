# Khai báo sử dụng AI

Nhật ký hỗ trợ AI của đồ án CSE3051, chủ đề CK08. C tổng hợp theo mẫu của giảng viên và cả nhóm bổ sung theo phần việc thực tế. Kết quả chạy ứng dụng và nghiệm thu được theo dõi tại [đánh giá](evaluation.md) và [checklist](teacher-checklist.md).

## Nhật ký sử dụng

| Thời điểm | Người sử dụng | Công cụ | Mục đích và phạm vi | Tệp/đầu ra | Cách xác minh và người xác minh | Trạng thái |
|---|---|---|---|---|---|---|
| 22/11/2026 | Người trao đổi với Codex, nhóm điền tên thật khi duyệt | Codex | Phân tích yêu cầu cung cấp qua ảnh và lập kế hoạch 3 tuần cho 3 thành viên | tasks/plan.md và tasks/todo.md trong bộ kế hoạch | Cả nhóm đối chiếu đề đầy đủ, bộ khung và thời gian thực tế; chưa xác nhận đã duyệt | Đề xuất cần nhóm rà soát |
| 23/11/2026 | A yêu cầu soạn SRS cho C rà soát; chưa điền tên thật | Codex điều phối/tra nguồn và Antigravity `gemini-4-hydrogen-medium` soạn | SRS toàn hệ thống dựa trên rubric, kế hoạch và hướng dẫn SRS công khai; một vòng yêu cầu sửa, Codex hiệu đính cuối | docs/srs.md; inputs/project-brief.md; inputs/srs-research.md | Codex đọc toàn văn, kiểm tra độc lập 27 mã yêu cầu, 18 kịch bản dự kiến, tham chiếu/truy vết M1–M9, 8 nhóm bàn giao và tính toàn vẹn bản sao; không chạy test ứng dụng | Bản nháp 0.1 đã được Codex rà soát; C và nhóm chưa phê duyệt/chốt 10 quyết định mở |
| 23/11/2026 | A yêu cầu xuất Word và giữ đầy đủ số mục | Codex dùng python-docx và Microsoft Word để xuất/kiểm tra bố cục | Chuyển định dạng từ SRS Markdown, giữ nội dung và hệ thống số mục 1., 2., 3., 12.1. | docs/SRS_CSE3051_v0.1.docx | Đối chiếu đủ nội dung đoạn văn và 9 bảng; giữ 27 yêu cầu, 18 kịch bản dự kiến, 10 quyết định mở và 19 tiêu đề có số; kiểm tra hình ảnh toàn bộ 8 trang | Hoàn tất xuất định dạng; trạng thái nội dung SRS vẫn là bản nháp 0.1 chờ nhóm duyệt |
| 04/12/2026 | A | Codex | Cập nhật tài liệu phân công D phụ trách kiểm thử M7 | Kế hoạch nhóm, checklist và tài liệu nghiệm thu M7 | Codex đối chiếu vai trò và đầu ra trong các tài liệu đã cập nhật | Đã cập nhật phân công |
| 05/12/2026 | A | Antigravity | Chuẩn hóa bộ JD và CV; ghi nhật ký đổi mã và ca mô phỏng | `CK08_200_tin_toi_uu.xlsx`, `CK08_62_ho_so_toi_uu.xlsx` lưu ở thư mục làm việc. Xem [data card](data-card.md). | Codex đối chiếu số dòng, 30/30/2 CV, nhãn và nhật ký. Bản JD có 42 ca thay thế mô phỏng (28 hợp lệ, 14 lừa đảo) và 169 hạn đã đổi so với bản đầu vào. | Có bộ dữ liệu thử. C còn rà căn cứ nhãn và chốt tập nghiệm thu. |
| 05/12/2026 | A | Codex | Đối chiếu báo cáo Antigravity với URD/SRS v0.2, workbook và nhánh Git. Đồng bộ tài liệu và phân công. | SRS, tài liệu kỹ thuật, kế hoạch, checklist, dữ liệu, đánh giá và hồ sơ nhóm trong repo | Đối chiếu các mốc, nguồn, nội dung code và trạng thái kiểm thử đã có. Ghi phần còn chờ ở từng tài liệu. | Cập nhật hồ sơ, kết quả nghiệm thu vẫn theo checklist. |
| 05/12/2026 | A | Antigravity rà chéo, Codex xác minh và sửa | Rà một bản tài liệu tại chat Đánh Giá Dự Án CK08. Kiểm phân công, SRS v0.2, cách chạy, nhánh A/B và các điều kiện đo. | Báo cáo làm việc `CK08_Ra_cheo_tai_lieu_2026-12-05.md`; bản chính nằm trong repo. | Codex đối chiếu từng góp ý với Word và mã nguồn. Ghi rõ nhánh clone, hai loại seed, ca công bằng ở tầng xếp hạng và các phần nghiệp vụ còn mở. Code nhánh A đã có đường gọi Qwen, còn lượt chạy có căn cứ trên web cần bằng chứng. | Đã hợp nhất góp ý vào bộ tài liệu chính. |
| 05/12/2026 | A | Antigravity chuyển dữ liệu, Codex kiểm thử độc lập | Trong chat Đánh Giá Dự Án CK08, chuyển 5 JD mô phỏng từ Excel sang payload API và danh mục test cho B. | `jd_payloads.json`, `catalog_pilot.json` trong gói A. Kết quả tại [đánh giá](evaluation.md). | Codex đối chiếu nguồn, chạy API với SQLite tạm, kiểm danh mục và hai ca CV thiếu dữ liệu. Hàm gợi ý được giả lập để kiểm dữ liệu vào. | Qua bước thử nhập API, chờ kiểm luồng duyệt và giao diện. |
| 05/12/2026 | A | Antigravity và Codex | Rà độc lập bộ 320 JD, đối chiếu mốc M9 và chuẩn bị danh mục Top 5. | `CK08_Ra_cheo_320_tin_2026-12-05.md`, gói `CK08_JD_dev_2026-12-05`. | Codex kiểm số dòng, mã tin, đối chiếu bản 200 dòng, xác minh nguồn một tin QA bổ sung và kiểm 30 đầu vào với bộ nhúng giả lập. | Có danh mục 277 tin cho dev. Kết quả Ollama và nghiệm thu TC-16 chờ điều kiện riêng. |

## Nội dung cần ghi thêm cho từng lần dùng

- Ai dùng, thời điểm, công cụ/model và cấu hình liên quan nếu biết chắc; không đoán tên phiên bản.
- Phạm vi: yêu cầu, thiết kế, code, test, dữ liệu, tài liệu hay nội dung trình bày.
- Tệp và commit/PR chịu ảnh hưởng; mô tả phần được chấp nhận, sửa lại hoặc loại bỏ.
- Người kiểm độc lập, lệnh/kịch bản kiểm, kết quả thực và đường dẫn bằng chứng.
- Với dữ liệu mô phỏng do AI gợi ý: ghi seed/cách sinh, cách gán nhãn và giới hạn. Không trình bày nhãn AI chưa rà soát như nhãn vàng do người xác minh.
- Với tài liệu/tuyên bố kỹ thuật: ghi nguồn được kiểm tra; với trích dẫn trong sản phẩm, kiểm đúng đoạn nguồn.

## Trách nhiệm của các thành viên

Mỗi người chịu trách nhiệm về phần mình nộp, phải giải thích được mã/luồng/kết quả liên quan và các phần chung của sản phẩm. AI không thay thế việc đọc mã, chạy test, đánh giá dữ liệu hoặc duyệt PR. Không ghi kết quả giả, không hồi tố lịch sử test trước mã và không khai báo một model/API đã chạy khi chỉ dùng mock.

Không đưa API key, mật khẩu, CV thật hoặc dữ liệu không được phép vào công cụ AI. Bảng này không chứa prompt có secret hay dữ liệu cá nhân.

## Bảng xác nhận cuối kỳ

| Thành viên | Phần đã kiểm và có thể giải thích | Bằng chứng | Ngày xác nhận |
|---|---|---|---|
| A | Chưa xác nhận | Chưa có | Chưa có |
| B | Chưa xác nhận | Chưa có | Chưa có |
| C | Chưa xác nhận | Chưa có | Chưa có |
| D | Chưa xác nhận | Chưa có | Chưa có |

## Repo và API phần A — 23/11/2026
A yêu cầu tạo repo/API theo rubric; sau đó yêu cầu lời giao diện tự nhiên như website thông thường. Codex thiết kế và viết phần API bảo mật, SQLite, seed, UI, launcher, CI và kiểm thử; dùng skill api-and-interface-design, security-and-hardening, frontend-ui-engineering và ai-text-humanizer. Native Codex reviewer rà rubric và cổng quyền, phát hiện lỗi snapshot phiên bản; Codex tái hiện RED rồi sửa. Antigravity gemini-4-hydrogen-medium soạn sáu tài liệu nháp bằng bounded workflow trong worktree riêng (conversation cb7900dd-1a1b-4f09-92db-88413d571afe), không sửa code; Codex đọc lại toàn bộ, sửa ROI và cập nhật trạng thái. Bộ cuối60 ca qua tại máy A; test-first gốc186bd43. Không dùng khóa cloud/model thật; chưa thay thế phần B/C. Không có commit hoặc hồ sơ đóng góp giả cho B/C.

## Ghép dữ liệu mẫu gợi ý CK08 — 26/11/2026

A nối API và web cho 3 ca gợi ý mẫu của B, có AI hỗ trợ.

## Nối gợi ý việc làm và phiên bản JD — 29/11/2026

A yêu cầu nối API và web. Antigravity Gemini 4 Neon Medium làm form gợi ý và test giao diện trong worktree riêng. Codex làm hợp đồng API, kiểm quyền, lưu lượt gợi ý, trạng thái JD và đối chiếu dữ liệu C. Hai commit test-first là `c3c19b1` và `5acecab`. Codex kiểm diff, chạy bộ test và thử Chrome qua BGE-M3 cục bộ. Máy chưa có Qwen3.5 9B, đã kiểm cách giữ hạng khi lý do tạm thiếu. Kết quả M9 trong test dùng bộ chấm giả lập để kiểm trạng thái.

## Cập nhật hợp đồng A/B và báo cáo dev — 09/12/2026

A dùng Codex sửa cách chuyển metadata học tập `null`, nhận bước kiểm chứng giải thích từ mã B, viết regression và cập nhật báo cáo/chỉ số/checklist. Codex tái hiện 8 lỗi trong 11 ca ban đầu, sau sửa bổ sung ca `false`, chạy toàn bộ 89 test (gồm 12 ca mới) và đối chiếu AST phần nhận từ B. Antigravity Gemini 4 Carbon Medium rà độc lập bản chụp thay đổi trong đúng chat Đánh Giá Dự Án CK08, chỉ ghi báo cáo, không thấy lỗi chặn; Codex xử lý hai góp ý nhỏ và chạy lại test. Kết quả kỹ thuật và phạm vi mô phỏng ghi tại [đánh giá](evaluation.md); chưa khóa ngưỡng hoặc chạy giữ riêng.

## Đổi giao diện và nạp/cập nhật CV — 09/12/2026

A yêu cầu giao diện tìm việc xoay quanh CV, có AI hỗ trợ. Antigravity Gemini 4 Carbon Medium triển khai API nối và giao diện trong worktree riêng, tiếp tục đúng chat Đánh Giá Dự Án CK08; Codex lập hợp đồng, duyệt diff và kiểm thử độc lập. API dùng ngoại lệ đã được A duyệt (600 dòng, thêm một lượt sửa); UI dùng giới hạn A duyệt (7 tệp, 1.400 dòng, hai lượt sửa). Sau hai lượt UI, Codex tái hiện và sửa ba dòng chặn phản hồi danh sách chọn lại CV cũ. UI cuối 1.383 dòng; bộ kiểm thử 109 ca đạt trên cả worktree và repo chính, thêm 27 kiểm tra Chromium. Phản hồi gợi ý trong kiểm tra giao diện là mô phỏng; các thao tác CV dùng API thật với dữ liệu tổng hợp. Chưa đo chất lượng Ollama hoặc tập giữ riêng trong gói này.

Codex dùng REA để ghi nhận giao diện trước/sau; các trang tham khảo công khai gặp bảo vệ Cloudflare nên không tuyên bố sao chép hay kiểm tra toàn bộ giao diện của họ. Skill Vercel Web Interface Guidelines được kiểm tra và cài từ nguồn chính thức ở phiên bản ghim; Impeccable hỗ trợ brief và duyệt thiết kế. Không thêm framework, CDN hoặc phụ thuộc chạy web. Bằng chứng và giới hạn nằm ở báo cáo redesign ngày 09/12.

## Tinh gọn Trang chủ/Hồ sơ, sửa trích xuất CV và gỡ dữ liệu mẫu — 09/12/2026

A yêu cầu tinh gọn trang `#viec-lam` thành 2 cột (1/3 hồ sơ ngắn + 2/3 việc làm phù hợp), gom tải/sửa/thay PDF về `#ho-so`, sửa trích xuất CV thực tế (mục dài >600 ký tự, tiêu đề Anh/Việt, dòng gạch đầu dòng chứa `:`, model trích xuất riêng `CK08_CV_EXTRACT_MODEL=qwen2.5:3b`, ngân sách 8.000 byte) và gỡ toàn bộ giao diện/dữ liệu mẫu mặc định (`app.run` chỉ nạp mẫu khi bật `--demo`). Antigravity `gemini-4-carbon-medium` thực hiện trong worktree riêng (10 tệp, 588 dòng) theo 2 lượt sửa có kiểm soát, sau đó nhận bàn giao ngữ cảnh khi quota Codex còn 6% và hoàn tất tích hợp theo yêu cầu trực tiếp của A. Bộ kiểm thử đạt 111/111 ca trên cả worktree và repo chính, 14/14 kiểm tra Chromium trên worktree, tạo bản sao DB sạch `var/live-2026-12-09/app.sqlite3` (giữ nguyên CV của người dùng và 20 tin thật, không sửa DB gốc). Trạng thái duyệt độc lập bởi Codex: `REVIEW_PENDING`; M7/M9 và tập giữ riêng chưa thay đổi trạng thái. Báo cáo chi tiết tại `D:/AI/outputs/CK08_Portal_profile_2026-12-09/RESULT.md`.
