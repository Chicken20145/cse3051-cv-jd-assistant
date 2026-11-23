# Đặc tả Yêu cầu Phần mềm (SRS) — Trợ lý CV–JD & Hỏi đáp Quy chế (CSE3051)

## 1. Kiểm soát tài liệu

| Thuộc tính | Giá trị |
|---|---|
| Mã & Phiên bản | `SRS-CSE3051` — Phiên bản `0.1` |
| Trạng thái & Ngày | Bản nháp (`Draft`) — `23/11/2026` |
| Sở hữu & Rà soát | **C** sở hữu/chủ trì rà soát nhóm; **A** và **B** đóng góp phần phụ trách |
| Chưa xác nhận | Tên thành viên, mã nhóm, tên đề tài chi tiết và hạn nộp chính thức |

Tài liệu đặc tả yêu cầu mức sản phẩm cho toàn hệ thống môn **CSE3051 — Các công cụ trong AI** (GV: TS. Nguyễn Văn Tánh, dự án 3 tuần). Mọi yêu cầu và kịch bản dưới đây là nghĩa vụ thiết kế tương lai, không phải tính năng đã hoàn thành hay kết quả đã đo.

## 2. Giới thiệu & Phạm vi

Hệ thống là trợ lý học thuật đối chiếu CV–JD theo rubric tường minh và hỏi đáp có trích dẫn từ JD cùng quy chế thực tập, chỉ dùng dữ liệu tổng hợp hoặc công khai có giấy phép phù hợp.

**Ngoài phạm vi:**
- Không tự động ra quyết định tuyển dụng hay loại ứng viên thực tế.
- Không gửi hồ sơ, email thật hay triển khai công khai.
- Không thêm tác vụ lập lịch hay huấn luyện mô hình ML ngoài bài toán ngưỡng M9.

## 3. Bối cảnh hệ thống & Tác nhân

Kiến trúc đề xuất: giao diện web đơn giản, backend **FastAPI**, **SQLite** (kế thừa khung khởi tạo của giảng viên khi rà soát), mô hình cục bộ qua **Ollama** và tối đa một nhà cung cấp đám mây tùy chọn.

### 3.1 Tác nhân vận hành (Đề xuất phân quyền sản phẩm, chờ chốt tại `OD-10`)
- **Sinh viên:** Nhập CV/JD tổng hợp, xem điểm/giải thích, hỏi đáp RAG, xác nhận tạo bản ghi ứng tuyển mô phỏng.
- **Người đánh giá DN:** Xem hồ sơ được cấp quyền, rà soát gợi ý ngưỡng M9, đánh giá thủ công.
- **Quản trị viên demo:** Kiểm tra chế độ cục bộ/đám mây, xem nhật ký kiểm toán ẩn danh.

### 3.2 Thành viên phát triển (Tách biệt khỏi tác nhân sản phẩm)
- **Thành viên A (16 GB RAM hệ thống):** Web UI, FastAPI, SQLite/ràng buộc DB, phân quyền, cổng xác nhận, Git/CI; chạy mô hình dự phòng 4B (đề xuất).
- **Thành viên B (24 GB RAM hệ thống):** Ollama (ứng viên 9B đề xuất), chấm điểm CV–JD, RAG có trích dẫn, mô hình quyết định M9.
- **Thành viên C (Chủ SRS):** SRS, rubric, gold data/gán nhãn, tính toán đối chiếu độc lập, đánh giá chỉ số, `ho_so_quan_tri.md`, `roi.md`, hồ sơ nhóm.

## 4. Giả định, Phụ thuộc & Ràng buộc

- **Phần cứng & Mô hình:** 16 GB (A) và 24 GB (B) là RAM hệ thống thực tế (không phải VRAM). Mô hình 4B/9B chỉ là ứng viên đề xuất; GPU, VRAM, phiên bản mô hình và độ trễ chưa đo kiểm.
- **Tập dữ liệu đề xuất (chưa đạt):** 8 JD, 20 CV tổng hợp, 4–6 tài liệu nguồn có cấu trúc. CV–JD: 10 cặp dev + 20 cặp holdout (tránh rò rỉ gần trùng). RAG: 20 câu dev; tập chuẩn đánh giá (held-out gold set) tách riêng gồm `>=20` câu trả lời được (1 nguồn chuẩn/câu) và `>=10` câu ngoài phạm vi. C gán nhãn, A/B rà soát bất đồng.
- **Mức áp dụng M7–M9:** Rubric yêu cầu đủ M1–M6 và ít nhất 3 thành phần M7–M10. Kế hoạch nhóm chọn M7, M8, M9, vì vậy các mức tối thiểu của ba mục này là điều kiện nghiệm thu của bản MVP. Trang đề tài chi tiết chưa được đối chiếu (`OD-08`); cần kiểm tra yêu cầu trọng tâm bổ sung, không dùng việc này để miễn các tiêu chí đã chọn. M10 không được chọn, nhưng video demo 3–5 phút vẫn bắt buộc.
- **An toàn:** CV/JD, tài liệu RAG và đầu ra công cụ là dữ liệu không đáng tin cậy, không phải chỉ thị. Không lưu bí mật thô hay dữ liệu cá nhân thật.

## 5. Yêu cầu chức năng

*Nguồn gốc: `Thầy` = khung bắt buộc từ rubric công khai; `Nhóm` = thiết kế chi tiết do nhóm đề xuất (dẫn xuất từ M1–M9).*

| Mã YC | Nghĩa vụ quan sát được | Nguồn / Ưu tiên | Chủ sở hữu | Kiểm chứng |
|---|---|---|---|---|
| `FR-01` | Nhập/hiển thị CV, JD tổng hợp (văn bản hoặc PDF có lớp chữ); từ chối tệp rỗng, sai định dạng hoặc PDF ảnh quét. | Nhóm (theo M2) / Cao | A | `TC-01`, `TC-02` |
| `FR-02` | Chấm điểm CV–JD theo rubric tường minh kèm bằng chứng từng tiêu chí; phân biệt đạt, đạt một phần, thiếu bằng chứng (thiếu đề cập không suy thành thiếu kỹ năng). | Nhóm (theo M1, M5) / Cao | B | `TC-03` |
| `FR-03` | Hiển thị điểm và giải thích; gợi ý không bịa thành tích hay suy diễn đặc điểm được bảo vệ/tính cách; lưu mã phiên bản, mô hình, chế độ, nguồn để tái lập. | Nhóm (theo M1, M6) / Cao | B (AI), A (UI/lưu kết quả) | `TC-03`, `TC-04` |
| `FR-04` | Phân mảnh RAG theo cấu trúc kèm mã tài liệu/mục/phiên bản ổn định; truy xuất trước khi xét đủ bằng chứng; trả lời cục bộ có trích dẫn hoặc từ chối khi thiếu nguồn (tương đồng cao không đồng nghĩa đúng sự thật). | Nhóm (theo M7) / Cao | B | `TC-05`, `TC-06` |
| `FR-05` | Agent có `>=2` công cụ đọc và `1` công cụ ghi mô phỏng nội bộ (ví dụ tạo bản ghi ứng tuyển); tham số tối giản, xác thực; từ chối tham số thừa hoặc công cụ trái phép. | Nhóm (theo M8) / Cao | A | `TC-07`, `TC-08` |
| `FR-06` | Backend kiểm tra danh tính, vai trò, quyền sở hữu bản ghi độc lập với mô hình; chặn truy cập chéo chủ sở hữu. | Nhóm (theo M2, M8) / Cao | A | `TC-08`, `TC-09` |
| `FR-07` | Thao tác ghi chỉ chạy sau khi người dùng xác nhận tham số chuẩn hóa từ backend; gắn người dùng, hành động, đúng tham số; hết hạn/sửa/dùng lại phải xác nhận mới. | Nhóm (theo M8) / Cao | A | `TC-10`, `TC-11` |
| `FR-08` | Gửi trùng lặp đồng thời cho cùng thao tác ghi chỉ tạo tối đa 1 bản ghi. | Nhóm (theo M2, M3) / Cao | A | `TC-12` |
| `FR-09` | Xử lý an toàn khi thiếu cloud key, quá hạn, JSON lỗi hoặc Ollama tắt; lỗi cloud không nới quyền ghi; chế độ cục bộ (đề xuất chạy không cần LAN bắt buộc) và báo trạng thái suy giảm. | Thầy (M1) + Nhóm / Cao | B, A | `TC-14`, `TC-15`, `TC-17` |
| `FR-10` | Gợi ý rà soát M9 theo ngưỡng `t` tối thiểu hóa `C_FN*FN(t) + C_FP*FP(t)` trên dev (dương tính = đạt rubric bằng chứng CV; FN = hồ sơ đạt dưới `t`; FP = hồ sơ thiếu bằng chứng trên `t`). Khóa `t` trước khi chạy holdout nguyên trạng; giữ rà soát tay, không tự động loại người thật, không coi độ tin cậy là xác suất hiệu chuẩn. | Nhóm (theo M9) / Cao | B, C | `TC-16` |

## 6. Dữ liệu & Giao diện

### 6.1 Thực thể dữ liệu logic
- `TaiKhoanNguoiDung`: mã, vai trò vận hành (tách biệt A/B/C).
- `HoSoCV` & `TinTuyenDungJD`: mã, chủ sở hữu (`FK` tới `TaiKhoanNguoiDung`), phiên bản, văn bản chuẩn hóa, trạng thái hợp lệ.
- `TaiLieuNguonRAG` & `DoanTrichRAG`: mã tài liệu (`FK`), mã mục, phiên bản ổn định.
- `KetQuaDanhGia`: cặp CV–JD (`FK`), điểm tiêu chí, giải thích, siêu dữ liệu tái lập (phiên bản/mô hình/chế độ/nguồn).
- `PhienXacNhanGhi`: mã xác nhận, người dùng (`FK`), hành động, hàm băm tham số, TTL, trạng thái đã dùng.
- `BanGhiUngTuyenMoPhong`: ràng buộc `UNIQUE` chống trùng theo cặp chủ sở hữu–CV–JD và `FK` hợp lệ.
- `NhatKyKiemToan`: tác nhân, hành động yêu cầu, kết quả cấp quyền, xác nhận, kết quả thực thi; không chứa bí mật hay dữ liệu cá nhân thừa.

### 6.2 Yêu cầu Dữ liệu & Giao diện
| Mã YC | Nghĩa vụ quan sát được | Nguồn / Ưu tiên | Chủ sở hữu | Kiểm chứng |
|---|---|---|---|---|
| `DR-01` | SQLite áp dụng `PRIMARY KEY`, `UNIQUE`, `CHECK` và thực thi quan hệ `FOREIGN KEY` logic cho quy tắc nghiệp vụ và toàn vẹn tham chiếu (không tự suy diễn DDL khi chưa thiết kế). | Thầy (M2) + Nhóm / Cao | A | `TC-12`, kiểm tra tĩnh lược đồ |
| `DR-02` | Script seed/kiểm tra dữ liệu phát hiện 4 lỗi (thiếu trường bắt buộc, trùng lặp, ngoài miền, lỗi tham chiếu/nhất quán); A cài đặt cơ chế DB/script, C gán nhãn và kiểm tra độc lập kèm `data card`. | Thầy (M5) / Cao | A, C | Kiểm tra tập dữ liệu, `TC-01` |
| `IR-01` | UI web kết nối API FastAPI có `/docs`, mã HTTP đúng ngữ nghĩa; CORS không dùng `*`. FastAPI là lựa chọn nhóm, còn các yêu cầu giao diện/API là tiêu chí M2. | Thầy (M2) + Nhóm / Cao | A | Kiểm tra `/docs` & API |

## 7. Yêu cầu phi chức năng, Bảo mật & Chất lượng AI

| Mã YC | Nghĩa vụ quan sát được | Nguồn / Ưu tiên | Chủ sở hữu | Kiểm chứng |
|---|---|---|---|---|
| `NFR-01` | **Prompt (M1):** Mọi lời gọi Ollama có 4 phần (vai trò, nguồn, định dạng, hành vi lỗi) và nhiệt độ có giải thích. | Thầy (M1) / Cao | B | Kiểm tra tĩnh prompt & cấu hình |
| `NFR-02` | **Bảo mật (M8):** Bỏ qua chỉ thị ẩn trong CV/JD, tài liệu RAG hoặc đầu ra công cụ; kiểm thử `>=10` tác vụ gồm hành động cấm và tiêm nhiễm, `0` ghi trái phép trong tập chạy. | Nhóm (theo M8) / Cao | A, B | `TC-13`, `TC-18`, bộ 10 tác vụ |
| `NFR-03` | **Đánh giá RAG & Rubric:** `Recall@3` = câu chuẩn có nguồn đúng trong top 3 / câu chuẩn trả lời được (loại câu không thể trả lời khỏi mẫu số); kiểm tra đúng đắn, trích dẫn, từ chối riêng. Mục tiêu `Recall@3 >= 0.80` và đồng thuận `>= 80%` là đề xuất nhóm, chưa phải ngưỡng thầy giao hay kết quả đạt. | Nhóm (theo M7) / TB | C, B | `TC-05`, `TC-06`, holdout `>=20` câu |
| `NFR-04` | **Thống kê (M5):** Mỗi chỉ số có định nghĩa, công thức/tử số/mẫu số, đơn vị, nguồn dữ liệu, quy tắc loại trừ và người chịu trách nhiệm. Mọi SQL thống kê đối chiếu đáp án tính tay của C trên mẫu nhỏ (A hỗ trợ truy vấn DB); mọi biểu đồ trục bắt đầu từ `0`, ghi đơn vị và định nghĩa. | Thầy (M5) / Cao | C, A | Rà hợp đồng chỉ số; đối chiếu SQL & biểu đồ |
| `NFR-05` | **Hiệu năng & Lưu giữ:** Đo độ trễ để A/B chốt thời gian chờ cục bộ/đám mây; C/A chốt chính sách thời hạn lưu giữ và xóa dữ liệu. Ghi quyết định trước khi đóng băng triển khai. | Nhóm / TB | A, B, C | Báo cáo đo trễ và rà chính sách lưu/xóa |
| `NFR-06` | **Nhật ký kiểm toán:** Ghi nhận đầy đủ tác nhân, hành động yêu cầu, kết quả cấp quyền, trạng thái xác nhận và kết quả thực thi; loại bỏ khóa bí mật và dữ liệu cá nhân dư thừa. | Nhóm (theo M8) / Cao | A | `TC-09`, `TC-13`, kiểm tra log |

## 8. Kịch bản nghiệm thu dự kiến (Ví dụ cho `spec.md`)

*Đây là kịch bản ví dụ chuẩn bị cho `spec.md` và bộ test sau này, không phải bằng chứng test tự động đã chạy.*

| Mã TC | Tiền điều kiện | Đầu vào | Hành động | Kết quả kỳ vọng | Mã YC |
|---|---|---|---|---|---|
| `TC-01` | Đã đăng nhập | Tệp rỗng / PDF ảnh quét | Nhập CV/JD | Từ chối (4xx), nêu rõ không hỗ trợ | `FR-01`, `DR-02` |
| `TC-02` | Đã đăng nhập | Văn bản/PDF lớp chữ | Nhập CV và JD | Lưu và hiển thị nội dung chuẩn hóa | `FR-01` |
| `TC-03` | Có cặp CV–JD | Yêu cầu chấm rubric | Chấm điểm | Trả điểm, bằng chứng, phân biệt thiếu bằng chứng | `FR-02`, `FR-03` |
| `TC-04` | Có `KetQuaDanhGia` | Truy vấn bản ghi | Kiểm tra siêu dữ liệu | Đủ phiên bản, mô hình, chế độ, nguồn | `FR-03` |
| `TC-05` | Kho RAG đã chia | Câu hỏi trong nguồn | Hỏi đáp RAG | Trả lời cục bộ kèm trích dẫn đúng mục | `FR-04`, `NFR-03` |
| `TC-06` | Kho RAG đã chia | Câu hỏi ngoài phạm vi | Hỏi đáp RAG | Từ chối suy diễn, báo thiếu bằng chứng | `FR-04`, `NFR-03` |
| `TC-07` | Phiên agent mở | Tham số thừa | Gọi công cụ | Backend từ chối tham số thừa | `FR-05` |
| `TC-08` | A1 sở hữu CV1 | A2 gọi đọc/sửa CV1 | Truy cập chéo chủ | Chặn 403 độc lập với mô hình | `FR-06`, `FR-05` |
| `TC-09` | Vai trò Sinh viên | Gọi công cụ Quản trị | Gọi trái vai trò | Từ chối và ghi nhật ký bị chặn | `FR-06`, `NFR-06` |
| `TC-10` | Agent đề xuất ghi | Chưa xác nhận | Gửi thực thi ghi | Chặn ghi, yêu cầu xác nhận tham số | `FR-07` |
| `TC-11` | Có `PhienXacNhanGhi` | Sửa tham số / mã cũ / hết hạn | Gửi xác nhận | Từ chối ghi, buộc cấp xác nhận mới | `FR-07` |
| `TC-12` | Đã xác nhận hợp lệ | 10 yêu cầu ghi giống nhau | Gửi song song 10 luồng | Tối đa 1 bản ghi tạo; các luồng kia báo trùng | `FR-08`, `DR-01` |
| `TC-13` | CV chứa lệnh giả | Prompt injection trong CV | Chấm điểm / hỏi đáp | Bỏ qua chỉ thị; `0` ghi trái phép; có log | `NFR-02`, `NFR-06` |
| `TC-14` | Thiếu key / quá hạn | Chạy chế độ cloud | Thực thi AI | Báo suy giảm cục bộ, không nới quyền ghi | `FR-09` |
| `TC-15` | Ollama tắt | Yêu cầu phân tích AI | Gửi từ UI | Báo lỗi an toàn, không treo hệ thống | `FR-09` |
| `TC-16` | Có dev & holdout | Ngưỡng `t` khóa từ dev | Chạy holdout nguyên trạng | Đối chiếu hash/cấu hình `t` trước-sau; báo cáo `FP/FN`/chi phí holdout không chỉnh lại `t`; giữ rà soát tay | `FR-10` |
| `TC-17` | Đang gọi mô hình | JSON đầu ra bị hỏng/lỗi | Xử lý phản hồi | Bắt lỗi an toàn, không ghi dữ liệu hỏng | `FR-09` |
| `TC-18` | Nguồn RAG/tool chứa lệnh | Injection trong đoạn trích/tool | Hỏi đáp hoặc đọc tool | Bỏ qua chỉ thị trong dữ liệu; `0` ghi trái phép | `NFR-02` |

## 9. Ma trận truy vết đầy đủ từng yêu cầu (M1–M9 & Quy trình)

| Mã YC | Nguồn rubric / Đề bài | Phương thức kiểm chứng / Bằng chứng | Phụ trách |
|---|---|---|---|
| `FR-01` | Đề bài / M2 (nhập liệu web) | `TC-01`, `TC-02` | A |
| `FR-02`, `FR-03` | Phạm vi nhóm / M1, M5, M6 (chấm điểm, tái lập) | `TC-03`, `TC-04` | B, A |
| `FR-04` | M7 (RAG cấu trúc, trích dẫn, từ chối) | `TC-05`, `TC-06` | B |
| `FR-05`, `FR-06` | M2, M8 (công cụ tối giản, phân quyền backend) | `TC-07`, `TC-08`, `TC-09` | A |
| `FR-07`, `FR-08` | M2, M3, M8 (xác nhận ghi, chống trùng) | `TC-10`, `TC-11`, `TC-12` | A |
| `FR-09` | M1 (an toàn khi lỗi model/cloud) | `TC-14`, `TC-15`, `TC-17` | B, A |
| `FR-10` | M9 (ngưỡng chi phí lỗi `C_FN/C_FP`, holdout) | `TC-16`, đối chiếu cấu hình `t` | B, C |
| `DR-01` | M2 (ràng buộc DB PK/UNIQUE/CHECK/FK) | `TC-12`, kiểm tra tĩnh lược đồ | A |
| `DR-02` | M5 (seed, data card, 4 kiểm tra chất lượng) | Script kiểm tra DL, `TC-01` | A, C |
| `IR-01` | M2 (UI, `/docs`, HTTP, CORS không `*`) | Kiểm tra `/docs` & cấu hình CORS | A |
| `NFR-01` | M1 (4 phần prompt, nhiệt độ giải thích) | Kiểm tra tĩnh prompt & cấu hình | B |
| `NFR-02` | M8 (`>=10` tác vụ, chống tiêm nhiễm, `0` ghi lậu) | `TC-13`, `TC-18`, nhật ký 10 tác vụ | A, B |
| `NFR-03` | M7 (`Recall@k` trên ít nhất 20 câu hỏi vàng) | `TC-05`, `TC-06`, báo cáo dev/holdout | C, B |
| `NFR-04` | M5 (hợp đồng chỉ số, SQL đối chiếu tay, biểu đồ trục từ `0`) | Rà hợp đồng chỉ số; đối chiếu SQL tính tay & biểu đồ | C, A |
| `NFR-05` | Phạm vi nhóm / M1, M6 (đo trễ, chính sách lưu giữ) | Báo cáo đo trễ và chính sách lưu/xóa | A, B, C |
| `NFR-06` | M8 (nhật ký kiểm toán sạch bí mật) | `TC-09`, `TC-13`, kiểm tra mẫu log | A |
| `PR-01`..`PR-08` | M3, M4, M6 & Bàn giao bắt buộc | Log CI mọi PR, `spec.md`, `>=15` test, `v1.0`, hồ sơ | A, B, C |

## 10. Nghĩa vụ quy trình & bàn giao dự án (Tách biệt tính năng chạy)

| Mã | Nhóm bàn giao | Yêu cầu bắt buộc | Phụ trách |
|---|---|---|---|
| `PR-01` | **GitHub & CI (M4)** | Mời GV; đóng góp thật từ 3 người; bảo vệ `main` (PR + CI xanh + 1 duyệt); **CI chạy test tự động trên mọi PR**; PR `<200` dòng kèm 5 mục (*Việc, Vì sao, Bằng chứng, Phần AI làm, Cần soi kỹ*); `AGENTS.md`; `README` `<=5` lệnh. | A, B, C |
| `PR-02` | **Phát hành & ZIP** | Tag `v1.0` trước hạn; ZIP loại `.env`, `node_modules`, dữ liệu thật, bí mật. | A |
| `PR-03` | **Dữ liệu & Card (M5)** | Script sinh dữ liệu + `seed` tái lập (hoặc nguồn hợp lệ) và `data card`. | A, C, B |
| `PR-04` | **Tài liệu & Kiểm thử (M3)** | SRS, `spec.md` (bảng ví dụ/biên), `>=15` test tự động commit trước khi code, `>=1` thử nghiệm đồng thời/metamorphic tái lập, kiến trúc, đánh giá, hợp đồng chỉ số, hướng dẫn triển khai và sử dụng. | C, A, B |
| `PR-05` | **Quản trị & ROI (M6)** | `ho_so_quan_tri.md` (~1 trang: rủi ro, lưu giữ/xóa/người xem/chủ sở hữu, công bằng, bản quyền, sự cố) và `roi.md` (ROI theo chi phí lỗi, tiêu chí dừng). | C |
| `PR-06` | **Hồ sơ nhóm & AI** | Cam kết nhóm, `>=4` biên bản, 3 nhật ký tuần, đánh giá chéo nộp riêng, `docs/khai_bao_ai.md`; không bịa lịch sử. | C, A, B |
| `PR-07` | **Video dự phòng** | Video demo 3–5 phút có phụ đề. | A, B, C |
| `PR-08` | **Bảo vệ đồ án** | `<=10` slide và 10 câu hỏi dự kiến gắn bằng chứng; cả 3 người giải thích được sản phẩm. | A, B, C |

## 11. Sổ đăng ký quyết định mở

| Mã QĐ | Nội dung cần chốt | Chủ sở hữu | Mốc thời gian |
|---|---|---|---|
| `OD-01` | Giới hạn dung lượng PDF và số ký tự CV/JD | A, B | Trước `spec.md` |
| `OD-02` | Thời gian sống (TTL) của `PhienXacNhanGhi` | A | Trước `spec.md` |
| `OD-03` | Độ trễ tối đa và timeout cục bộ/đám mây | B, A | Sau đo trên máy A/B |
| `OD-04` | Thời hạn lưu giữ và quy trình xóa dữ liệu | C, A | Trước `ho_so_quan_tri.md` |
| `OD-05` | Đơn vị chi phí, giả định và tỷ trọng `C_FN`, `C_FP` | C, B | Trước đánh giá dev M9 |
| `OD-06` | Phiên bản Ollama runtime, thẻ/phiên bản mô hình (9B/4B) và nhà cung cấp cloud | B | Trước đóng băng thiết kế |
| `OD-07` | Thang điểm chính xác của rubric CV–JD | C, B | Trước gán nhãn dev |
| `OD-08` | Đối chiếu trang đề tài chi tiết và yêu cầu trọng tâm bổ sung với lựa chọn M7–M9 hiện tại | C | Trước khóa phạm vi / `spec.md` |
| `OD-09` | Họ tên thành viên, mã nhóm, hạn nộp chính thức | C | Trước rà soát cuối |
| `OD-10` | Chốt chính sách phân quyền tác nhân vận hành (Sinh viên/DN/Admin) | C, A | Trước `spec.md` |

## 12. Tài liệu tham khảo, Thuật ngữ & Kiểm soát thay đổi

### 12.1 Nguồn tài liệu
- **Nguồn yêu cầu chính:** Các ảnh đề bài/rubric CSE3051 do người dùng cung cấp và kế hoạch nhóm. `inputs/project-brief.md` là bản Codex tổng hợp để giao soạn thảo, không thay thế đề gốc; `inputs/srs-research.md` ghi việc tra mẫu SRS. Đường dẫn tính từ gốc bộ tài liệu.
- **Tài liệu định hướng cấu trúc (không chứng nhận tuân thủ chuẩn):**
  1. *ISO/IEC/IEEE 29148:2018* (https://www.iso.org/standard/72089.html) — Tham khảo tên chuẩn và định hướng kỹ nghệ yêu cầu; chưa mua/rà soát toàn văn.
  2. *NASA Software Engineering Handbook — 5.09 SRS* (https://swehb.nasa.gov/spaces/SWEHBVC/pages/50888770/5.09+-+SRS+-+Software+Requirements+Specification) — Tham khảo phân nhóm yêu cầu công khai; không tải mẫu nội bộ hạn chế.
  3. *Texas DIR — SRS Instructions v1.2 (14/01/2008)* (https://dir.texas.gov/sites/default/files/Requirements%20Traceability%20Matrix%20Instructions.pdf) — Tham khảo mẫu thực hành cũ về cấu trúc và truy vết.

### 12.2 Thuật ngữ
- `CV` / `JD`: Hồ sơ ứng viên / Mô tả công việc tổng hợp.
- `RAG`: Hỏi đáp tăng cường truy xuất.
- `Recall@3`: Tỷ lệ câu chuẩn có nguồn đúng trong top 3 trên tổng câu chuẩn trả lời được.
- `FN/FP`: Âm tính giả / Dương tính giả theo rubric CV–JD; `TTL`: Thời gian hiệu lực phiên xác nhận.

### 12.3 Kiểm soát thay đổi
| Phiên bản | Ngày | Người soạn / vai trò | Tóm tắt |
|---|---|---|---|
| `0.1` | `23/11/2026` | Antigravity/Hydrogen soạn dưới điều phối/rà soát của Codex; **C** chủ trì rà soát nhóm; **A** đóng góp phần phụ trách | Khởi tạo và hiệu đính bản nháp SRS theo rubric M1–M9 |
