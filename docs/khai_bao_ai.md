# Khai báo sử dụng AI

Đây là bản khởi tạo cho hồ sơ đồ án CSE3051. Khi chuyển vào repository sản phẩm, cập nhật theo việc sử dụng thực tế và mẫu giảng viên. Chưa có hoạt động lập trình, chạy test hoặc kết quả đánh giá sản phẩm nào được xác nhận từ bản kế hoạch này.

## Nhật ký sử dụng

| Thời điểm | Người sử dụng | Công cụ | Mục đích và phạm vi | Tệp/đầu ra | Cách xác minh và người xác minh | Trạng thái |
|---|---|---|---|---|---|---|
| 22/11/2026 | Người trao đổi với Codex, nhóm điền tên thật khi duyệt | Codex | Phân tích yêu cầu cung cấp qua ảnh và lập kế hoạch 3 tuần cho 3 thành viên | tasks/plan.md và tasks/todo.md trong bộ kế hoạch | Cả nhóm đối chiếu đề đầy đủ, bộ khung và thời gian thực tế; chưa xác nhận đã duyệt | Đề xuất cần nhóm rà soát |
| 23/11/2026 | A yêu cầu soạn SRS cho C rà soát; chưa điền tên thật | Codex điều phối/tra nguồn và Antigravity `gemini-4-hydrogen-medium` soạn | SRS toàn hệ thống dựa trên rubric, kế hoạch và hướng dẫn SRS công khai; một vòng yêu cầu sửa, Codex hiệu đính cuối | docs/srs.md; inputs/project-brief.md; inputs/srs-research.md | Codex đọc toàn văn, kiểm tra độc lập 27 mã yêu cầu, 18 kịch bản dự kiến, tham chiếu/truy vết M1–M9, 8 nhóm bàn giao và tính toàn vẹn bản sao; không chạy test ứng dụng | Bản nháp 0.1 đã được Codex rà soát; C và nhóm chưa phê duyệt/chốt 10 quyết định mở |
| 23/11/2026 | A yêu cầu xuất Word và giữ đầy đủ số mục | Codex dùng python-docx và Microsoft Word để xuất/kiểm tra bố cục | Chuyển định dạng từ SRS Markdown, giữ nội dung và hệ thống số mục 1., 2., 3., 12.1. | docs/SRS_CSE3051_v0.1.docx | Đối chiếu đủ nội dung đoạn văn và 9 bảng; giữ 27 yêu cầu, 18 kịch bản dự kiến, 10 quyết định mở và 19 tiêu đề có số; kiểm tra hình ảnh toàn bộ 8 trang | Hoàn tất xuất định dạng; trạng thái nội dung SRS vẫn là bản nháp 0.1 chờ nhóm duyệt |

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

## Repo và API phần A — 23/11/2026
A yêu cầu tạo repo/API theo rubric; sau đó yêu cầu lời giao diện tự nhiên như website thông thường. Codex thiết kế và viết phần API bảo mật, SQLite, seed, UI, launcher, CI và kiểm thử; dùng skill api-and-interface-design, security-and-hardening, frontend-ui-engineering và ai-text-humanizer. Native Codex reviewer rà rubric và cổng quyền, phát hiện lỗi snapshot phiên bản; Codex tái hiện RED rồi sửa. Antigravity gemini-4-hydrogen-medium soạn sáu tài liệu nháp bằng bounded workflow trong worktree riêng (conversation cb7900dd-1a1b-4f09-92db-88413d571afe), không sửa code; Codex đọc lại toàn bộ, sửa ROI và cập nhật trạng thái. Bộ cuối60 ca qua tại máy A; test-first gốc186bd43. Không dùng khóa cloud/model thật; chưa thay thế phần B/C. Không có commit hoặc hồ sơ đóng góp giả cho B/C.

## Ghép dữ liệu mẫu gợi ý CK08 — 26/11/2026

A nối API và web cho 3 ca gợi ý mẫu của B, có AI hỗ trợ.

## Nối gợi ý việc làm và phiên bản JD — 29/11/2026

A yêu cầu nối API và web. Antigravity Gemini 4 Neon Medium làm form gợi ý và test giao diện trong worktree riêng. Codex làm hợp đồng API, kiểm quyền, lưu lượt gợi ý, trạng thái JD và đối chiếu dữ liệu C. Hai commit test-first là `c3c19b1` và `5acecab`. Codex kiểm diff, chạy bộ test và thử Chrome qua BGE-M3 cục bộ. Máy chưa có Qwen3.5 9B, đã kiểm cách giữ hạng khi lý do tạm thiếu. Kết quả M9 trong test dùng bộ chấm giả lập để kiểm trạng thái.

## Thử ghép Ollama trên máy B — 29/11/2026

Codex đối chiếu JSON hồ sơ, viết ca kiểm thử và nối bộ BGE-M3/Qwen3.5 9B của B vào launcher. Đã dùng kết quả gợi ý, chấm hồ sơ và hỏi đáp qua web cục bộ để kiểm tra đường truyền. Dữ liệu thử là hồ sơ và tin mô phỏng. Antigravity không truy cập được mã trong lượt rà chỉ đọc vì quyền chạy lệnh ở chế độ không tương tác. Kết quả này chưa xác nhận mô hình trên máy A hoặc nghiệm thu CK08.

## Cập nhật 11/12/2026
Codex trực tiếp hợp nhất mã web/API với nhánh Ollama và gói mô hình bàn giao ngày 10/12/2026, bổ sung kiểm thử hợp đồng, kiểm tra SHA-256 và đồng bộ URD/SRS v0.4. Các trợ lý Codex rà soát độc lập mã và bản tài liệu kết xuất. Không có lượt Antigravity triển khai mới trong phần việc này. Người dùng cần rà soát, hiểu và xác nhận bản bàn giao; nội dung này không thay biên bản phê duyệt của thành viên.

## Cập nhật 15/12/2026

Theo yêu cầu của người phụ trách web, Antigravity Gemini 4 Neon Medium triển khai hội thoại hỏi đáp và bộ đếm token trong worktree riêng, sử dụng skill delegating-to-antigravity, aiproxy-budget-balancer, test-driven-development và verification-before-completion. Có hai lượt sửa trong giới hạn 12 tệp và 800 dòng, bản cuối 769 dòng. Codex và một trợ lý Codex rà mã độc lập. Codex kiểm tra 207 bài Python, 18 kiểm thử con và 8 ca JavaScript đều qua, đồng thời thử trình duyệt với dữ liệu và phản hồi kiểm thử có kiểm soát. Bộ 100 câu trên Ollama thật chưa chạy lại. Codex phụ trách commit, nhánh bàn giao, CI và tài liệu, không tự xác nhận phê duyệt thay nhóm.
