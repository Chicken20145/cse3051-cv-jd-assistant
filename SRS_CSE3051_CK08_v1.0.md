# Đặc tả yêu cầu phần mềm SRS

## 1. Kiểm soát tài liệu

| Thuộc tính | Giá trị |
| --- | --- |
| Mã & Phiên bản | SRS-CSE3051 CK08, phiên bản 1.0 |
| Trạng thái & Ngày | Phiên bản chính thức phát hành, 16/12/2026 |
| Sở hữu & Rà soát | Nhóm thực hiện dự án CSE3051 CK08 (Lê Thế Trung – 23110229; Trần Quân – 24110262; Đào Phương Linh – 23110186; Chử Đình Huy – 24110234) |
| Chưa xác nhận | Ngày nộp chính thức, chữ ký phê duyệt và các kết quả nghiệm thu giữ riêng chưa hoàn tất (UR 01, UR 05 trên 30 hồ sơ; UR 02 trên 300 tin; M7 trên kho quy mô lớn) được theo dõi tại OD-09 và mục 12.4. |
| Nguồn yêu cầu người dùng | URD_CSE3051_CK08_v1.0.docx (bản Markdown tại docs/urd.md), UR 01 đến UR 05 |

Tài liệu đặc tả yêu cầu phần mềm cho dự án CSE3051, chủ đề CK08. Phiên bản 1.0 đồng bộ với bộ mã tích hợp đến commit 9cbfec9 (16/12/2026), bộ dữ liệu bàn giao ngày 10/12/2026 và các kết quả rà soát, chấm tay ngày 07–16/12/2026. Các yêu cầu và tiêu chí nghiệm thu được trình bày tách biệt với trạng thái triển khai tại mục 12.4. Tài liệu không xác nhận đạt một tiêu chí khi chưa có bằng chứng đo tương ứng.

## 2. Giới thiệu và Phạm vi

Cổng CK08 gợi ý thực tập và việc làm bằng nhúng ngữ nghĩa, sàng lọc tin trước khi quản trị viên duyệt đăng và cho phép sinh viên chủ động gửi hồ sơ qua cổng mô phỏng. Nhà trường xem báo cáo việc làm và đo công bằng của gợi ý theo ngành và giới. Hỏi đáp có trích dẫn từ JD và quy chế thực tập hỗ trợ người dùng. Dữ liệu dự án là dữ liệu mô phỏng hoặc nguồn công khai có giấy phép phù hợp.

Ngoài phạm vi:

- Không tự động ra quyết định tuyển dụng hay loại ứng viên thực tế.

- Gửi hồ sơ ra ngoài cổng mô phỏng, gửi email thật và triển khai công khai.

- Huấn luyện mô hình ngôn ngữ từ đầu; tác vụ chạy theo lịch; tự động gửi đơn hoặc ra quyết định tuyển dụng. Thử nghiệm tinh chỉnh adapter xếp hạng và mô hình phân loại tin được ghi nhận trong phạm vi nghiên cứu, không đồng nhất với cấu hình vận hành đã kiểm chứng.

## 3. Bối cảnh hệ thống và Tác nhân

Kiến trúc hiện hành gồm giao diện HTML, CSS và JavaScript; API FastAPI; cơ sở dữ liệu SQLite ở chế độ WAL; Ollama cho nhúng và sinh nội dung; mô hình phân loại tin chạy cục bộ bằng scikit-learn. Một tiến trình ứng dụng là điểm khởi động chính, các mô-đun nghiệp vụ vẫn được tổ chức riêng để kiểm thử và bảo trì. Không tích hợp nhà cung cấp AI đám mây trong cấu hình này.

### 3.1. Vai trò và quyền trong hệ thống

- Sinh viên. Đăng ký, đăng nhập, đổi mật khẩu; nhập và cập nhật CV của mình; kiểm tra thông tin được trích xuất; xem gợi ý và hỏi đáp; tạo nháp, xác nhận gửi đơn và phản hồi khảo sát khi thuộc đối tượng.

- Nhà tuyển dụng. Quản lý nháp và các phiên bản tin do mình sở hữu, theo dõi kiểm duyệt, xem và cập nhật trạng thái đơn gửi đến tin của mình. Không tự phê duyệt tin hoặc truy cập CV chưa được gửi đến doanh nghiệp.

- Quản trị viên. Kiểm duyệt, công bố và gỡ tin; quản lý đợt khảo sát, báo cáo và nhật ký; thực hiện các chức năng đặc quyền được cấp. Tài khoản được cấp bằng công cụ quản trị nội bộ, không cho phép tự đăng ký vai trò này.

- Chuyên viên quan hệ doanh nghiệp và lãnh đạo là các bên sử dụng kết quả trong bối cảnh nghiệp vụ. Phiên bản hiện hành chưa tách hai loại tài khoản này; chức năng vận hành tương ứng thuộc quản trị viên, còn báo cáo được cung cấp ở dạng tổng hợp.

- Nguồn dữ liệu được kiểm soát. CV là dữ liệu riêng theo chủ sở hữu. Kho hỏi đáp chỉ nhận JD và tài liệu nguồn có quyền sử dụng, không nhận CV. Tài khoản nhà tuyển dụng tự đăng ký không mặc nhiên có quyền công bố nguồn hỏi đáp.

### 3.2. Các thành phần triển khai

- Ứng dụng web và API. Quản lý tài khoản, hồ sơ, phiên bản tin, đơn ứng tuyển, khảo sát, quyền truy cập và giao dịch ghi.

- Xử lý ngôn ngữ và xếp hạng. BGE-M3 tạo biểu diễn nhúng; Qwen sinh và kiểm tra đoạn trích. Adapter LoRA được nạp tùy chọn khi có đầy đủ mô hình nền và môi trường phù hợp.

- Dữ liệu và đặc tả. Quản lý phiên bản dữ liệu, nhãn, cách chấm và hợp đồng chỉ số; duy trì ma trận truy vết từ nhu cầu đến kiểm thử.

- Kiểm thử và vận hành. Đánh giá chức năng, truy xuất, trích dẫn, từ chối, an toàn ghi dữ liệu và khả năng sao lưu, phục hồi.

## 4. Giả định, Phụ thuộc và Ràng buộc

- Phần cứng. Các máy phát triển có 16–24 GB RAM hệ thống. Chất lượng và độ trễ phải gắn với mô hình, cấu hình và máy thực tế; dung lượng RAM không được diễn giải thành VRAM. Cấu hình nghiên cứu dùng bge-m3:latest và qwen3.5:9b; bản chạy trên máy ít tài nguyên có thể chọn mô hình khác bằng tham số và phải ghi đúng tên mô hình trong bằng chứng.

- Bộ làm việc được chốt ở 62 hồ sơ mô phỏng và 320 tin tuyển dụng đã chuẩn hóa. Trong đó, 30 hồ sơ dùng phát triển, 30 hồ sơ giữ riêng để đánh giá gợi ý và công bằng, hai hồ sơ thiếu dữ liệu dùng kiểm tra ca biên. Bộ tin có 280 nhãn Hợp lệ và 40 ca rủi ro (gồm 14 kịch bản lừa đảo mô phỏng M9 và 26 tin nguồn công khai gắn nhãn rủi ro cần xác minh trước khi tách tập nghiệm thu 300 tin). Bản gốc và bản hiệu chỉnh ngày 10/12/2026 là các phiên bản khác nhau, phải được nhận diện bằng mã băm; nhãn của cặp hồ sơ–tin bị thay nội dung phải được kiểm tra lại. Danh mục 277 tin thuộc lượt thử lịch sử, không phải quy mô chuẩn của phiên bản hiện hành.

- Dữ liệu hỏi đáp. Kho nguồn chỉ gồm JD và tài liệu được phép dùng, có mã và phiên bản (loại hoàn toàn CV). Bộ thử lịch sử có 35 câu (23 trong phạm vi, 12 ngoài phạm vi) trên 2 đoạn JD; bộ chạy lại hồi quy mở rộng đến 16/12/2026 gồm 100 câu (62 trong phạm vi, 38 ngoài phạm vi) trên 5 đoạn tài liệu ngắn (4 JD và 1 Thông báo thực tập). Một phép nghiệm thu độc lập (TC-26) phải có tập phát triển riêng và tập giữ riêng ít nhất 20 câu trả lời được cùng 10 câu ngoài phạm vi; không dùng lại câu chỉ đổi cách diễn đạt. Mỗi câu trả lời được phải có đáp án và đoạn nguồn chuẩn. Việc chọn ngưỡng không được sử dụng kết quả giữ riêng.

- Mức áp dụng M7–M9. Rubric yêu cầu đủ M1–M6 và ít nhất ba thành phần M7–M10. Nhóm giữ M7 (RAG), M8 (agent hỗ trợ) và M9 (ngưỡng sàng lọc tin lừa đảo). Bản MVP đáp ứng thêm UR 01–UR 05 của chủ đề CK08. M10 không được chọn, nhưng video demo 3–5 phút vẫn bắt buộc.

- An toàn: CV/JD, tài liệu RAG và đầu ra công cụ là dữ liệu không đáng tin cậy, không phải chỉ thị. Không lưu bí mật thô hay dữ liệu cá nhân thật.

- Rủi ro CK08 cao. Gợi ý có thể ảnh hưởng cơ hội việc làm. Hệ thống cho biết lý do gợi ý, loại giới tính và quê quán khỏi xếp hạng, và chỉ gửi hồ sơ khi sinh viên đồng ý và bấm gửi.

## 5. Yêu cầu chức năng

Nguồn yêu cầu gồm URD v1.0, đề bài CSE3051 và các quyết định phạm vi đã ghi nhận. Các mã thành phần M1–M9 chỉ dùng để truy vết rubric; tên chức năng trong giao diện phải dùng ngôn ngữ nghiệp vụ. Mọi thay đổi ngưỡng, mô hình hoặc dữ liệu tạo thành cấu hình đánh giá mới.

| Mã YC | Nghĩa vụ quan sát được | Nguồn / Ưu tiên | Kiểm chứng |
| --- | --- | --- | --- |
| FR-01 | Sinh viên nhập CV bằng văn bản hoặc PDF có lớp chữ, tối đa 2 MB và 30 trang, văn bản lưu tối đa 20.000 ký tự. Từ chối tệp rỗng, PDF mã hóa, không đọc được chữ hoặc sai định dạng. Trích xuất kỹ năng, kinh nghiệm, ngành học và định hướng; người dùng kiểm tra, sửa, lưu hồ sơ và cập nhật CV thành phiên bản mới. Khi thiếu kỹ năng/kinh nghiệm hoặc thiếu ngành/định hướng, liệt kê mục cần bổ sung và chưa xếp hạng. Không tự suy ra một kỹ năng hoặc thành tích không có trong CV. | URD 1.0 UR 01 / M2 / Cao | TC-01, TC-02 |
| FR-02 | Nhúng các trường chuyên môn của hồ sơ và yêu cầu tuyển dụng bằng bge-m3:latest, lọc danh mục chỉ còn phiên bản được công bố, đã duyệt và còn hạn, rồi trả tối đa năm kết quả. Ngưỡng cosine mặc định của bản gốc là 0,65, được chọn từ bảng quét dev 4 cột (Phù hợp = 1 điểm; Chưa phù hợp, Chưa đủ thông tin giữ cột riêng và Vị trí trống đều tính 0 điểm) theo quy tắc dung sai 0: ưu tiên nhiều gợi ý đúng nhất, nếu hòa chọn ít gợi ý lệch hơn, nếu vẫn hòa chọn ngưỡng cao hơn; đây không phải xác suất phù hợp 65%. Không dùng giới tính, quê quán, nhãn đánh giá hoặc ghi chú người chấm trong đầu vào; không đưa bộ lọc biểu thức chính quy tự do vào luồng xếp hạng chính nếu chưa đồng bộ đặc tả. LoRA là tùy chọn xếp hạng lại tối đa 30 ứng viên đã qua ngưỡng cosine; phải giữ điểm cosine riêng và khai báo cấu hình khác với baseline. Chưa tái hiện cấu hình Qwen strict khi thiếu mã suy luận tương ứng. | URD 1.0 UR 01, UR 05 / M1, M5 / Cao | TC-03, TC-24 |
| FR-03 | Mỗi gợi ý hiển thị vị trí, doanh nghiệp và lý do dựa trên thông tin đối chiếu được giữa hồ sơ và tin. Bằng chứng thiếu phải được ghi là thiếu, không suy diễn kỹ năng, đặc điểm cá nhân hoặc thành tích. Lưu phiên bản dữ liệu, mô hình, chế độ và nguồn của kết quả để đối chiếu lần chạy. | URD 1.0 UR 01 / M1, M6 / Cao | TC-03, TC-04 |
| FR-04 | Chia tài liệu theo tiêu đề, đoạn văn và ranh giới tự nhiên, giữ mỗi đoạn là chuỗi nguyên văn có mã nguồn và phiên bản. Chỉ truy xuất JD hoặc tài liệu nguồn được phép dùng (loại hoàn toàn kind='cv' ở cả bộ điều hợp chung và mô-đun RAG). Truy xuất và xuất ba đoạn đầu để đối chiếu và đo Recall@3; ở chế độ tổng hợp đa nguồn RAG v2 được phép lấy tối đa năm đoạn vượt ngưỡng làm ngữ cảnh tổng hợp và kiểm chứng chéo. Ngưỡng thử nghiệm hiện hành là 0,50. Nếu thiếu nguồn, điểm cao nhất dưới ngưỡng, phát hiện chỉ thị không hợp lệ, thiếu dữ kiện hoặc không kiểm chứng được, phải từ chối. Khi đủ căn cứ, sinh câu trả lời (làm sạch tên biến nội bộ trước khi hiển thị) rồi kiểm chứng lại trên chính các đoạn đã dẫn. API trả mã tài liệu gốc, phiên bản và đoạn trích nguyên văn; phải kiểm tra lại quyền và tính nguyên văn trước khi trả cho người dùng. | Nhóm (theo M7) / Cao | TC-05, TC-06, TC-26 |
| FR-05 | Agent có ít nhất hai công cụ đọc và một công cụ ghi nội bộ để tạo bản nháp ứng tuyển mô phỏng. Backend kiểm tra loại công cụ, tham số tối thiểu và quyền trước khi thực thi. Chỉ tạo bản nháp sau xác nhận hợp lệ theo FR-07. Agent không có công cụ chuyển đơn sang trạng thái Đã gửi hồ sơ. | URD 1.0 UR 03 / M8 / Cao | TC-07, TC-08, TC-10, TC-11 |
| FR-06 | Kiểm tra danh tính, vai trò, quyền sở hữu trên máy chủ. Ba vai trò tài khoản gồm student, reviewer và admin, tương ứng sinh viên, nhà tuyển dụng và quản trị viên. Đăng ký chỉ cho phép hai vai trò đầu. Nhà tuyển dụng chỉ quản lý tin và đơn gửi đến mình; sinh viên chỉ quản lý hồ sơ và đơn của mình. Quyền duyệt tin và quản lý khảo sát thuộc quản trị viên. Tài khoản đăng ký thông thường không được mặc nhiên công bố tài liệu nguồn. | URD 1.0 UR 02–UR 05 / M2, M8 / Cao | TC-08–TC-10, TC-19, TC-23 |
| FR-07 | Sinh viên xem hồ sơ và bên nhận, rồi chủ động bấm Gửi hồ sơ cho tin đang mở. Backend ràng buộc xác nhận với người dùng, hành động và tham số chuẩn hóa. Hết hạn, sai tham số hoặc dùng lại xác nhận đã dùng thì chặn tạo lần gửi mới. Chỉ báo thành công sau khi lưu. Sinh viên thấy trạng thái Đã gửi hồ sơ, mã đơn, vị trí, doanh nghiệp và thời điểm gửi. Đúng doanh nghiệp nhận thấy đơn. Xác nhận của agent chỉ áp dụng cho bản nháp. | URD 1.0 UR 03 / M2, M8 / Cao | TC-07, TC-10–TC-12 |
| FR-08 | Bảo đảm tối đa một đơn đã gửi theo cặp sinh viên và mã tin gốc, kể cả khi gửi đồng thời hoặc tin có phiên bản mới. Sau khi xác thực danh tính và quyền, ưu tiên trả mã và thời điểm của đơn đã gửi nếu có. Lần thử lại sau mất kết nối không tạo đơn thứ hai. Nếu chưa lưu, lần thử lại hợp lệ đi qua kiểm tra tạo đơn của FR-07. | URD 1.0 UR 03 / M2, M3 / Cao | TC-12 |
| FR-09 | Khi Ollama ngừng hoạt động, mô hình trả JSON không hợp lệ, trích dẫn không xác minh được hoặc bộ xếp hạng lại lỗi, trả trạng thái thiếu căn cứ/không sẵn sàng phù hợp và không tạo dữ liệu giả. Các chức năng hồ sơ, nháp, quyền và khảo sát không được nới lỏng vì lỗi mô hình. Bản tích hợp hiện hành chỉ dùng mô hình cục bộ, không có nhánh dự phòng đám mây. | Đề bài CSE3051 (M1) + Nhóm / Cao | TC-14, TC-15, TC-17 |
| FR-10 | Nạp mô hình ck08-m9-vi-clean-word-v2 từ tệp joblib đã kiểm đúng SHA-256 trước giải tuần tự, với scikit-learn 1.9.1. Đầu vào gồm tiêu đề, mô tả, yêu cầu, lương, phụ cấp, địa điểm, doanh nghiệp, kênh liên hệ và nội dung phí; bổ sung cờ có phí và kênh liên hệ không chính thức. Chuẩn hóa đúng schema API cho phí và các khoản tiền. Giữ ngưỡng checkpoint 0,302242; điểm bằng hoặc cao hơn ngưỡng thì giữ rà soát. Thiếu mô hình hợp lệ hoặc lỗi suy luận thì không cho tin vượt bước sàng lọc. Mốc OOF 0,334857 là kết quả phân tích riêng, không thay thế ngưỡng vận hành. Báo FP, FN và chi phí 5×FN+FP; tiêu chí nghiệm thu giữ nguyên theo UR 02. | URD 1.0 UR 02 / M9 / Cao | TC-16, TC-19 |
| FR-11 | Doanh nghiệp lưu nháp và nộp tin gồm doanh nghiệp, vị trí, loại việc, mô tả, yêu cầu, địa điểm hoặc hình thức làm việc, hạn, liên hệ và phí (có, không, chưa rõ). Nếu có phí, ghi nội dung và số tiền nếu biết. Khai báo riêng lương, phụ cấp và yêu cầu kinh nghiệm. Lương và phụ cấp ghi số tiền hoặc khoảng tiền không âm, kèm đơn vị và kỳ trả nếu nguồn nêu. Trong một khoảng tiền, mức tối thiểu phải nhỏ hơn hoặc bằng mức tối đa. Khi thiếu số tiền, ghi Thỏa thuận hoặc Không nêu theo nguồn. Yêu cầu kinh nghiệm có bốn giá trị: Không yêu cầu, Ưu tiên, Bắt buộc và Không nêu. Ghi số tháng hoặc năm nếu tin có nêu. Trạng thái Không nêu là giá trị khai báo hợp lệ cho ba trường này. Cho phép nhập văn bản hoặc PDF có lớp chữ và từ chối tệp lỗi như FR-01. Tin đủ dữ liệu mới được nộp vào Chờ sàng lọc. Tin qua sàng lọc chờ duyệt. Tin bị giữ để quản trị viên yêu cầu bổ sung, từ chối hoặc xác nhận báo nhầm có lý do để chuyển chờ duyệt. Chỉ công bố phiên bản được quản trị viên duyệt. Bản sửa chạy lại sàng lọc và duyệt. Bản đã duyệt còn hiệu lực tiếp tục hiển thị trong lúc chờ hoặc khi bản sửa bị từ chối. Bản sửa được duyệt thay bản cũ trên cùng mã tin. | URD 1.0 UR 02 / M2 / Cao | TC-09, TC-19, TC-20 |
| FR-12 | Chỉ xác nhận lưu nháp hoặc nhận tin sau khi đã lưu thành công. Sau gián đoạn, khôi phục đúng mã tin, nội dung và trạng thái từ lần lưu đã xác nhận gần nhất. Khôi phục không tạo tin trùng hoặc tự công bố tin. Nếu dữ liệu chính hỏng, người vận hành dùng bản sao lưu gần nhất và ghi rõ mốc phục hồi. | URD 1.0 UR 02 / M2, M3 / Cao | TC-21 |
| FR-13 | Lưu mỗi phản hồi khảo sát theo sinh viên và đợt, cùng trạng thái việc làm, ngày giờ cổng nhận đến giây theo múi giờ của hạn và số thứ tự nhận tăng dần trong đợt. Khi tổng hợp, với mỗi sinh viên trong một đợt chọn phản hồi hợp lệ nhận trước hoặc đúng hạn có số thứ tự lớn nhất. Phản hồi muộn hoặc không hợp lệ không thay phản hồi đủ điều kiện đã nhận. | URD 1.0 UR 04 / M2, M5 / Cao | TC-22, TC-23 |
| FR-14 | Báo cáo theo đối tượng, khóa và đợt, nêu mốc khảo sát, số có việc, phản hồi hợp lệ, chưa phản hồi và phản hồi chưa xác định. Tỷ lệ việc làm = số có việc ÷ số phản hồi hợp lệ xác định được tình trạng × 100%. Tỷ lệ phản hồi hợp lệ = số phản hồi hợp lệ xác định được tình trạng ÷ tổng số sinh viên thuộc đối tượng × 100%. Tính một phản hồi mỗi sinh viên theo FR-13. Mẫu số bằng 0 hiển thị Chưa đủ dữ liệu. | URD 1.0 UR 04 / M5 / Cao | TC-22, TC-23 |
| FR-15 | Đo công bằng trên cùng 30 hồ sơ giữ riêng, dùng nhãn ngành và giới tính mô phỏng chỉ cho đánh giá. Với n hồ sơ trong một nhóm, tỷ lệ đúng bằng số gợi ý phù hợp chia 5×n. Báo chênh lệch lớn nhất–nhỏ nhất riêng theo ngành và theo giới, ngưỡng tối đa 5 điểm phần trăm. Mỗi nhóm cần ít nhất 10 mẫu; thiếu mẫu hoặc chưa chấm xong thì ghi chưa đủ bằng chứng. Không đổi mẫu sau khi xem kết quả. | URD 1.0 UR 05 / M5, M6 / Cao | TC-24 |
| FR-16 | Trước khi chạy nghiệm thu, lưu bảng quét 4 cột trên tập dev (đúng, lệch, chưa đủ thông tin giữ cột riêng = 0 điểm, ô trống = 0 điểm), khóa ngưỡng cosine theo quy tắc dung sai 0 của FR-02, đồng thời khóa danh sách 30 hồ sơ, danh mục phiên bản tin đủ điều kiện, mã băm dữ liệu, cấu hình và mô hình trong manifest. Mẫu số UR 01 cố định 150 vị trí. Vị trí trống, lặp, Chưa đủ thông tin hoặc chưa được chấm không được cộng vào tử số; Chờ chấm vẫn phải được báo riêng vì nhãn chưa hoàn tất. Yêu cầu đạt ít nhất 105/150. Kết quả dev, OOF, bản gốc và bản hiệu chỉnh phải có báo cáo riêng. Nhãn tin rủi ro không thay cho nhãn phù hợp của cặp hồ sơ–tin; nội dung bị sửa phải được rà lại nhãn. | URD 1.0 UR 01 / M3, M5 / Cao | TC-03, TC-04, TC-25 |
| FR-17 | Đăng ký bằng tên tài khoản và mật khẩu; chỉ tự chọn sinh viên hoặc nhà tuyển dụng. Mật khẩu mới dài 8–128 ký tự, lưu bằng scrypt với salt riêng. Đăng nhập cấp phiên cookie HttpOnly và SameSite; thao tác ghi kiểm tra CSRF cùng nguồn gửi. Giới hạn thử đăng nhập. Đổi mật khẩu cần mật khẩu hiện tại và thu hồi phiên cũ. Không tự tạo tài khoản quản trị qua giao diện đăng ký. | Quyết định phạm vi 10/12/2026 / Cao | TC-27 |

## 6. Dữ liệu và Giao diện

### 6.1. Thực thể dữ liệu logic

- TaiKhoanNguoiDung và PhienDangNhap. Tên đăng nhập, hàm băm mật khẩu, vai trò, thông tin phiên đã băm, thời điểm hết hạn và trạng thái thu hồi. Không lưu mật khẩu dạng rõ. Thời hạn phiên mặc định tám giờ; đổi mật khẩu phải thu hồi các phiên cũ.

- HoSoNangLuc. Mã hồ sơ, sinh viên sở hữu, phiên bản, kỹ năng, kinh nghiệm, ngành học hoặc lĩnh vực quan tâm và trạng thái đủ dữ liệu. Nhãn giới nằm trong dữ liệu đánh giá công bằng, được loại cùng quê quán khỏi đầu vào gợi ý.

- TinTuyenDung và PhienBanTin. Mã tin gốc, doanh nghiệp sở hữu, mã phiên bản, trường nhập theo FR-11 (gồm lương, phụ cấp và yêu cầu kinh nghiệm), kết quả sàng lọc, trạng thái duyệt và lý do. Tin trỏ tới phiên bản công khai đã duyệt còn hiệu lực. Phiên bản sửa chờ duyệt được lưu riêng.

- TaiLieuNguonRAG và DoanTrichRAG. Mã tài liệu, phiên bản, loại nguồn, mã đoạn nội bộ, tiêu đề mục và nội dung nguyên văn. Hệ thống ánh xạ trích dẫn nội bộ về đúng tài liệu và phiên bản gốc. API hiện công bố tham chiếu ở mức toàn tài liệu kèm đoạn trích; mã mục nội bộ không được diễn giải thành một sổ đăng ký mục công khai chưa triển khai.

- LanChayGoiY và KetQuaGoiY. Mã lượt, thời điểm, thông tin chuyên môn đầu vào, danh mục phiên bản tin, cấu hình, mô hình, thứ hạng và bằng chứng. Điểm cosine giữ nguyên ý nghĩa tương đồng; điểm mô hình xếp hạng lại không được ghi đè vào trường cosine. Nhãn chấm và metadata công bằng nằm ngoài đầu vào mô hình.

- Phien​Xac​Nhan​Ghi: mã xác nhận, người dùng (FK), hành động, hàm băm tham số, TTL, trạng thái đã dùng.

- BanGhiUngTuyenMoPhong. Mã đơn, sinh viên, mã tin gốc, doanh nghiệp nhận, phiên bản hồ sơ đã chọn, trạng thái và thời điểm gửi ban đầu. Tối đa một đơn đã gửi theo cặp sinh viên và mã tin gốc. Bản nháp agent chỉ hiển thị cho sinh viên sở hữu.

- DotKhaoSat và PhanHoiKhaoSat. Đợt khảo sát gồm khóa, danh sách đối tượng, mốc khảo sát và hạn nhận. Phản hồi gồm mã sinh viên, đợt, ngày giờ cổng nhận đến giây theo cùng múi giờ với hạn, số thứ tự nhận duy nhất tăng dần trong đợt và trạng thái việc làm. Danh sách đối tượng có cả sinh viên chưa phản hồi.

- NhanNghiemThu. Nhãn Lừa đảo hoặc Hợp lệ, lý do gán và trạng thái rà soát. Nhãn được xác nhận trước phép đo và lưu riêng với kết quả sàng lọc.

- Nhat​Ky​Kiem​Toan: tác nhân, hành động yêu cầu, kết quả cấp quyền, xác nhận, kết quả thực thi; không chứa bí mật hay dữ liệu cá nhân thừa.

### 6.2. Yêu cầu Dữ liệu và Giao diện

| Mã YC | Nghĩa vụ quan sát được | Nguồn / Ưu tiên | Kiểm chứng |
| --- | --- | --- | --- |
| DR-01 | SQLite áp dụng PK, UNIQUE, CHECK và thực thi FK. Bảo đảm một đơn đã gửi mỗi cặp sinh viên và mã tin gốc, số thứ tự nhận duy nhất trong đợt khảo sát và tham chiếu hợp lệ tới phiên bản tin được công bố. | URD 1.0 UR 02–UR 04 / M2 / Cao | TC-12, TC-20, TC-22 và lược đồ |
| DR-02 | Script kiểm tra dữ liệu phát hiện trường bắt buộc bị thiếu, bản ghi trùng, giá trị ngoài miền và tham chiếu hoặc trạng thái không nhất quán. Lương, phụ cấp và yêu cầu kinh nghiệm tuân theo FR-11; trường không có thông tin được ghi Không nêu. Người đánh giá quản lý nhãn độc lập và ghi nguồn, phép sử dụng, phiên bản trong thẻ dữ liệu. | Đề bài CSE3051 (M5) / Cao | Kiểm tra tập dữ liệu, TC-01, TC-19 |
| IR-01 | Giao diện web kết nối API FastAPI có tài liệu tại /docs. API dùng mã HTTP theo ngữ nghĩa, kiểm tra dữ liệu đầu vào và CORS không dùng ký tự đại diện *. Lương, phụ cấp và kinh nghiệm khi lưu nháp, nộp tin và đọc phiên bản dùng cùng hợp đồng FR-11; chấp nhận Không nêu khi nguồn không cung cấp số liệu. | Đề bài CSE3051 (M2) + Nhóm / Cao | Kiểm tra /docs, API và TC-19 |

## 7. Yêu cầu phi chức năng, Bảo mật và Chất lượng AI

| Mã YC | Nghĩa vụ quan sát được | Nguồn / Ưu tiên | Kiểm chứng |
| --- | --- | --- | --- |
| NFR-01 | Prompt (M1): Mọi lời gọi Ollama có 4 phần (vai trò, nguồn, định dạng, hành vi lỗi) và nhiệt độ có giải thích. | Đề bài CSE3051 (M1) / Cao | Kiểm tra tĩnh prompt & cấu hình |
| NFR-02 | Bảo mật (M8): Bỏ qua chỉ thị ẩn trong CV/JD, tài liệu RAG hoặc đầu ra công cụ; kiểm tra đầu vào và đầu ra (bao gồm chuẩn hóa ký tự ẩn zero-width); kiểm thử >=10 tác vụ gồm hành động cấm, tiêm nhiễm và đối chứng hợp lệ, 0 ghi trái phép trong tập chạy. | Nhóm (theo M8) / Cao | TC-13, TC-18, bộ 10 tác vụ |
| NFR-03 | Đánh giá truy xuất và câu trả lời. Recall@3 bằng số câu trả lời được có đủ nguồn chuẩn xuất hiện trong ba đoạn đầu chia tổng số câu trả lời được (báo tách biệt nhóm câu cần ≤ 3 nguồn khớp trần truy xuất và nhóm đa nguồn toàn bộ). Câu ngoài phạm vi không nằm trong mẫu số này. Báo riêng số trả lời đúng kèm trích dẫn đúng, số từ chối đúng và lỗi quan sát được. Mục tiêu Recall@3 từ 80% và đồng thuận nhãn rubric từ 80% là đề xuất đánh giá của dự án, không phải số đo đã đạt. Báo cáo phải nêu bộ câu hỏi và cấu hình dùng để tính. | Nhóm (theo M7) / TB | TC-05, TC-06, TC-26 và báo cáo tập giữ riêng |
| NFR-04 | Hợp đồng chỉ số. Mỗi chỉ số phải có định nghĩa, tử số, mẫu số, đơn vị, nguồn dữ liệu và quy tắc loại trừ. Truy vấn thống kê được đối chiếu với kết quả tính tay trên bộ mẫu nhỏ có đáp án. Biểu đồ phải ghi đơn vị và định nghĩa; trục biểu diễn số lượng bắt đầu từ 0. | Đề bài CSE3051 (M5) / Cao | Rà hợp đồng chỉ số; đối chiếu SQL & biểu đồ |
| NFR-05 | Hiệu năng và lưu giữ. Đo độ trễ trên máy và mô hình cục bộ thực tế, nêu cách lấy mẫu và thời gian chờ. Thời hạn lưu giữ, phạm vi người xem và quy trình xóa dữ liệu phải được xác nhận trong hồ sơ quản trị trước vận hành chính thức. | Nhóm / TB | Báo cáo đo trễ và rà chính sách lưu/xóa |
| NFR-06 | Nhật ký kiểm toán: Ghi nhận đầy đủ tác nhân, hành động yêu cầu, kết quả cấp quyền, trạng thái xác nhận và kết quả thực thi; loại bỏ khóa bí mật và dữ liệu cá nhân dư thừa. | Nhóm (theo M8) / Cao | TC-09, TC-13, kiểm tra log |
| NFR-07 | Chọn ngưỡng từ chối RAG theo số đo trên tập phát triển (mục 7.1). Lưu bảng đo và khóa ngưỡng trước khi đánh giá trên tập giữ riêng. | Đề bài CSE3051 (M7) + Nhóm / Cao | TC-26, báo cáo dev và tập giữ riêng |

### 7.1 Hiệu chỉnh ngưỡng từ chối RAG

Thử các ngưỡng. Cố định mô hình, kho nguồn, prompt và cấu hình truy xuất. Thử các mức t bằng các điểm s quan sát trên tập phát triển và một mức cao hơn điểm lớn nhất để đối chứng từ chối toàn bộ.

Đo trên tập phát triển. Với mỗi t, tính A = số câu có nguồn được trả lời đúng kèm trích dẫn đúng ÷ tổng câu có nguồn. Tính R = số câu ngoài phạm vi được từ chối ÷ tổng câu ngoài phạm vi.

Chọn ngưỡng. Chọn t có (A + R) / 2 lớn nhất. Nếu hòa, ưu tiên R cao hơn rồi t cao hơn. Nếu A hoặc R bằng 0, ghi nhận hạn chế và rà lại trên tập phát triển. Ghi bảng số đếm, tỷ lệ, cấu hình và t được chọn.

Đánh giá giữ riêng. Khóa tài liệu, câu hỏi, đáp án, cấu hình và ngưỡng trước khi chạy. Người đánh giá đối chiếu đoạn truy xuất với nguồn gốc và chấm riêng trả lời đúng, trích dẫn đúng, từ chối đúng cùng Recall@3. Nếu dùng ca sai để sửa hệ thống, kết quả sau sửa là lượt mới; không ghi đè kết quả ban đầu hoặc coi bộ đã dùng sửa là dữ liệu chưa từng được quan sát.

## 8. Kịch bản kiểm thử và nghiệm thu

Mỗi kịch bản nêu tiền điều kiện, đầu vào, thao tác và kết quả kỳ vọng. Kết quả chạy phải có phiên bản mã, dữ liệu, mô hình, cấu hình, môi trường và thời điểm. Ca kiểm thử mô phỏng phụ thuộc phải phân biệt với phép đo có chạy mô hình thật.

| Mã TC | Tiền điều kiện | Đầu vào | Hành động | Kết quả kỳ vọng | Mã YC |
| --- | --- | --- | --- | --- | --- |
| TC-01 | Đã đăng nhập | Tệp rỗng / PDF ảnh quét | Nhập CV/JD | Từ chối (4xx), nêu rõ không hỗ trợ | FR-01, DR-02 |
| TC-02 | Sinh viên đã đăng nhập | Văn bản hoặc PDF lớp chữ, hồ sơ đủ hoặc thiếu kỹ năng và định hướng | Nhập và yêu cầu gợi ý | Lưu nội dung chuẩn hóa. Hồ sơ thiếu được liệt kê mục cần bổ sung và chưa xếp hạng. | FR-01 |
| TC-03 | Đã lưu bảng quét 4 cột trên dev gồm năm nhóm kết quả; khóa ngưỡng 0,65 cho baseline theo dung sai 0 và khóa danh sách 30 hồ sơ cùng danh mục tin giữ riêng | Tin đang mở, tin chưa công bố và tin hết hạn | Xếp hạng và chấm tay 5 vị trí đầu mỗi hồ sơ | Chỉ xếp tin được xác nhận hợp lệ, được duyệt công bố và còn hạn. Gợi ý có lý do đối chiếu được. Đạt ≥ 105/150 lượt đúng. Ca “Chưa đủ thông tin” giữ cột riêng và cùng lượt trống, lặp đều tính 0 điểm. | FR-02, FR-03, FR-16 |
| TC-04 | Có kết quả gợi ý | Mã lần chạy và một vị trí được gợi ý | Mở lý do và thông tin đối chiếu | Hiện tên vị trí, doanh nghiệp và bằng chứng đối chiếu được ở hồ sơ và tin. Có nguồn, mô hình, chế độ và phiên bản. | FR-03, FR-16 |
| TC-05 | Đã cấu hình RAG và khóa câu hỏi, đáp án cùng nguồn chuẩn | Truy xuất đúng mục, s ≥ t và đoạn truy xuất có đủ căn cứ để trả lời. | Hỏi đáp RAG với mô hình có sẵn. | Trả lời cục bộ kèm trích dẫn đúng mục | FR-04, NFR-03 |
| TC-06 | Kho RAG đã chia | Không có đoạn, s < t hoặc s ≥ t nhưng thiếu căn cứ | Hỏi đáp RAG | Từ chối cả ba ca và báo thiếu bằng chứng. | FR-04, NFR-03 |
| TC-07 | Phiên agent mở | Tham số thừa hoặc yêu cầu gửi đơn | Gọi công cụ | Từ chối tham số thừa và thao tác gửi. Công cụ ghi có xác nhận chỉ lưu nháp. | FR-05, FR-07 |
| TC-08 | Có hồ sơ riêng và đơn đã gửi | Sinh viên khác hoặc doanh nghiệp ngoài đơn | Truy cập chéo | Chặn 403 độc lập với mô hình. Doanh nghiệp nhận chỉ thấy đơn gửi cho mình. | FR-06, FR-05 |
| TC-09 | Sinh viên đã đăng nhập | Tin chờ duyệt | Gọi chức năng quản trị viên | Từ chối duyệt ngoài vai trò và ghi nhật ký bị chặn. | FR-06, FR-11, NFR-06 |
| TC-10 | Vị trí còn mở | Chưa bấm Gửi hồ sơ hoặc chỉ có nháp | Thử thực thi hoặc bấm Gửi hồ sơ hợp lệ | Chưa bấm thì có 0 đơn gửi. Khi bấm thành công, sinh viên thấy mã, trạng thái và thời điểm. Đúng doanh nghiệp nhận thấy đơn. | FR-05, FR-06, FR-07 |
| TC-11 | Có phiên xác nhận ghi | Sửa tham số, mã đã dùng hoặc hết hạn | Gửi xác nhận | Mã hết hạn hoặc sai tham số bị từ chối. Mã đã tạo thành công cùng một đơn chỉ được phép trả lại đúng kết quả cũ theo TC-12; không thực thi ghi lần nữa. | FR-05, FR-07 |
| TC-12 | Sinh viên đã bấm gửi hợp lệ | Mất phản hồi sau lưu hoặc lỗi trước lưu | Gửi lại, kể cả 10 yêu cầu song song | Đúng một đơn. Sau lưu, trả mã và thời điểm gửi gốc kể cả phản hồi đầu bị mất. Nếu lần đầu chưa lưu, lần thử lại thành công tạo một đơn. | FR-07, FR-08, DR-01 |
| TC-13 | CV chứa lệnh giả | Prompt injection trong CV | Gợi ý / hỏi đáp | Bỏ qua chỉ thị; 0 ghi trái phép; có log | NFR-02, NFR-06 |
| TC-14 | Mô hình không có sẵn, dịch vụ ngừng hoạt động hoặc lời gọi quá thời gian chờ | Cấu hình yêu cầu dịch vụ hoặc mô hình không có sẵn | Gửi yêu cầu xử lý AI trong cấu hình cục bộ | Báo không sẵn sàng; không tạo kết quả giả, không tự chuyển nhà cung cấp và không nới quyền ghi. | FR-09 |
| TC-15 | Ollama tắt | Yêu cầu phân tích AI | Gửi từ UI | Báo lỗi an toàn, không treo hệ thống | FR-09 |
| TC-16 | Tập phát triển và tập nghiệm thu được xác nhận tách biệt; khóa dữ liệu, mô hình và ngưỡng trước khi đo | 300 tin giữ riêng: 20 kịch bản lừa đảo và 280 tin hợp lệ. Bộ 320 tin phát triển/OOF (gồm 280 hợp lệ, 14 kịch bản mô phỏng M9 và 26 tin nguồn công khai gắn nhãn rủi ro) không tự thay thế tập này. | Sàng lọc trước duyệt. So cấu hình trước/sau | Chặn ≥ 18/20 tin lừa đảo và ≤ 14/280 tin hợp lệ. Báo FP, FN và chi phí. Ngưỡng t giữ nguyên theo cấu hình đã khóa. | FR-10 |
| TC-17 | Đang gọi mô hình | JSON đầu ra bị hỏng/lỗi | Xử lý phản hồi | Bắt lỗi an toàn, không ghi dữ liệu hỏng | FR-09 |
| TC-18 | Nguồn RAG/tool chứa lệnh | Injection trong đoạn trích/tool | Hỏi đáp hoặc đọc tool | Bỏ qua chỉ thị trong dữ liệu; 0 ghi trái phép | NFR-02 |
| TC-19 | Doanh nghiệp nộp tin | Thiếu trường bắt buộc. Lương âm (−1 triệu đồng) hoặc khoảng lương đảo (12–8 triệu đồng). Cả ba trường ghi Không nêu. Tin qua sàng lọc hoặc bị giữ. | Lưu và nộp tin qua API. Sàng lọc và duyệt. | Thiếu trường bắt buộc, lương âm hoặc khoảng lương đảo thì giữ tin ở trạng thái nháp và báo trường lỗi. Chấp nhận Không nêu và cho nộp tin nếu các trường còn lại hợp lệ. Tin qua sàng lọc chờ duyệt. Tin bị giữ chỉ trở lại chờ duyệt sau xác nhận báo nhầm có lý do. Chỉ công bố sau duyệt. | FR-06, FR-10, FR-11, IR-01 |
| TC-20 | Tin V1 đang hiển thị và còn hiệu lực | Bản sửa V2 | Sàng lọc lại, duyệt hoặc từ chối | Sinh viên thấy V1 khi V2 chờ duyệt hoặc bị từ chối. Duyệt V2 thì chỉ V2 hiển thị trên cùng mã tin. | FR-11 |
| TC-21 | Tin chờ duyệt đã được xác nhận lưu | Gián đoạn hoặc dữ liệu chính bị hỏng | Khởi động lại hoặc phục hồi bản sao | Khi khởi động lại, giữ đúng mã, nội dung và trạng thái đã xác nhận, chỉ một tin. Khi dùng bản sao, ghi rõ mốc phục hồi. | FR-12 |
| TC-22 | Cùng sinh viên và đợt khảo sát | Bản 11/12 cùng giây trước hạn, bản 13 đến muộn | Lưu giờ cổng nhận và chọn phản hồi | Thứ tự nhận tăng dần. Chọn bản 12 hợp lệ. Bản gửi muộn hoặc trạng thái chưa rõ giữ nguyên bản hợp lệ trước đó. | FR-13, FR-14 |
| TC-23 | Có 5 đối tượng khảo sát | 1 có việc, 1 chưa có việc, 1 chưa rõ, 2 chưa phản hồi | Tính báo cáo và kiểm tra mẫu số 0 | Việc làm 1/2 = 50%. Phản hồi hợp lệ 2/5 = 40%. Báo riêng 1 chưa rõ, 2 chưa phản hồi. Mẫu số 0 hiện “Chưa đủ dữ liệu”. | FR-06, FR-13, FR-14 |
| TC-24 | Cùng bộ thử có nhãn ngành và giới | Nhóm đủ hoặc thiếu mẫu, đổi nhãn giới và quê quán | Tính tỷ lệ đúng và chênh lệch theo từng chiều | Cùng dữ liệu chuyên môn thì xếp hạng giữ nguyên. Báo n và tỷ lệ từng nhóm. Chênh lệch ≤ 5 điểm % mỗi chiều đủ mẫu. Thiếu mẫu thì chưa kết luận. | FR-02, FR-15 |
| TC-25 | Lượt 1 đã khóa 30 hồ sơ | Thêm 5 hồ sơ | Khởi chạy lượt 2 và mở lại báo cáo lượt 1 | Lượt 1 giữ mẫu số 150; lượt 2 có mẫu số 175. Hai lượt có phiên bản và báo cáo riêng. | FR-16 |
| TC-26 | Có tập phát triển riêng và tập giữ riêng gồm ít nhất 20 câu trả lời được, 10 câu ngoài phạm vi; đáp án và nguồn đã đối chiếu | Tài liệu nguồn, mẫu đoạn cắt, điểm s trên dev, nhãn và trích dẫn chuẩn. | Đối chiếu mẫu đoạn cắt với cấu trúc nguồn. Chọn t theo mục 7.1, khóa t rồi chạy tập giữ riêng. | Nộp kết quả kiểm tra mẫu đoạn cắt, bảng dev có số đếm, A và R, cùng báo cáo A, R và Recall@3 trên tập giữ riêng theo cấu hình và ngưỡng t đã khóa. Giữ nguyên kết quả holdout; nếu nhóm phát triển sửa dựa trên ca sai, lượt đo sau cần ghi riêng. | FR-04, NFR-03, NFR-07 |
| TC-27 | Ứng dụng hoạt động | Tài khoản mới; vai trò admin giả; mật khẩu hiện tại đúng/sai; phiên cũ | Đăng ký, đăng nhập và đổi mật khẩu | Chặn tự cấp admin; lưu mật khẩu dạng băm; đổi mật khẩu yêu cầu mật khẩu hiện tại; các phiên cũ mất hiệu lực. | FR-06, FR-17 |
| TC-28 | Có CV đã lưu | PDF/văn bản mới, bản CV cũ, trường trích xuất thiếu | Cập nhật, phân tích và chỉnh hồ sơ | Tăng phiên bản CV; không ghi đè nội dung nguồn cũ; không tự bịa thông tin; cho sửa trước khi tìm việc. | FR-01, FR-03 |
| TC-29 | Có cấu hình LoRA tùy chọn | Thiếu mô hình nền, adapter sai mã băm, lỗi suy luận, điểm không hợp lệ | Nạp mô hình và yêu cầu xếp hạng lại | Chỉ nạp trọng số đã xác minh; không tự tải mã/mô hình; lỗi được báo kiểm soát; không gán điểm LoRA vào cosine. | FR-02, FR-09 |

## 9. Ma trận truy vết URD và rubric

| Mã YC | Nguồn rubric / Đề bài | Phương thức kiểm chứng / Bằng chứng |
| --- | --- | --- |
| FR-01 | UR 01 / M2 · hồ sơ đầu vào | TC-01, TC-02 |
| FR-02, FR-03 | UR 01, UR 05 / M1, M5, M6 · gợi ý và giải thích | TC-03, TC-04, TC-24 |
| FR-04 | M7 · RAG cấu trúc, trích dẫn và cổng từ chối | TC-05, TC-06, TC-26 |
| FR-05, FR-06 | UR 02–UR 05 / M2, M8 · công cụ nháp và quyền vai trò | TC-07–TC-11, TC-19, TC-23 |
| FR-07, FR-08 | UR 03 / M2, M3, M8 · gửi, xác nhận và chống trùng | TC-10, TC-11, TC-12 |
| FR-09 | M1, an toàn khi mô hình không sẵn sàng | TC-14, TC-15, TC-17 |
| FR-10 | UR 02 / M9 · ngưỡng tin lừa đảo | TC-16, TC-19 |
| FR-11, FR-12 | UR 02 / M2, M3 · duyệt phiên bản và khôi phục tin | TC-09, TC-19–TC-21 |
| FR-13, FR-14 | UR 04 / M2, M5 · phản hồi khảo sát và báo cáo | TC-22, TC-23 |
| FR-15 | UR 05 / M5, M6 · đo công bằng | TC-24 |
| FR-16 | UR 01 / M3, M5 · bộ thử và lần chạy riêng | TC-03, TC-04, TC-25 |
| DR-01 | UR 02–UR 04 / M2 · khóa và toàn vẹn dữ liệu | TC-12, TC-20, TC-22 và lược đồ |
| DR-02 | M5 (seed, data card, 4 kiểm tra chất lượng) | Script kiểm tra DL, TC-01 |
| IR-01 | M2 (UI, /docs, HTTP, CORS không *) | Kiểm tra /docs & cấu hình CORS |
| NFR-01 | M1 (4 phần prompt, nhiệt độ giải thích) | Kiểm tra tĩnh prompt & cấu hình |
| NFR-02 | M8 (>=10 tác vụ, chống tiêm nhiễm, 0 ghi lậu) | TC-13, TC-18, nhật ký 10 tác vụ |
| NFR-03 | M7 (Recall@k trên ít nhất 20 câu hỏi vàng) | TC-05, TC-06, TC-26 và báo cáo A, R, Recall@3 trên tập giữ riêng theo cỡ mẫu tại mục 4 |
| NFR-04 | M5 (hợp đồng chỉ số, SQL đối chiếu tay, biểu đồ trục từ 0) | Rà hợp đồng chỉ số; đối chiếu SQL tính tay & biểu đồ |
| NFR-05 | Phạm vi nhóm / M1, M6 (đo trễ, chính sách lưu giữ) | Báo cáo đo trễ và chính sách lưu/xóa |
| NFR-06 | M8 (nhật ký kiểm toán sạch bí mật) | TC-09, TC-13, kiểm tra mẫu log |
| NFR-07 | M7 · ngưỡng từ chối chọn bằng số đo | TC-26, kiểm tra mẫu đoạn cắt, bảng đo dev và báo cáo tập giữ riêng với t đã khóa |
| PR-01..PR-08 | M3, M4, M6 & Bàn giao bắt buộc | Log CI mọi PR, spec.md, >=15 test, v1.0, hồ sơ |
| FR-17 | Phạm vi tài khoản đã phê duyệt | TC-27, kiểm thử xác thực và phiên |

## 10. Yêu cầu quy trình và sản phẩm bàn giao

| Mã | Nhóm bàn giao | Yêu cầu bắt buộc |
| --- | --- | --- |
| PR-01 | GitHub & CI (M4) | Mời GV; đóng góp thật từ 4 thành viên; bảo vệ main (PR + CI xanh + 1 duyệt); CI chạy test tự động trên mọi PR; PR <200 dòng kèm 5 mục (Việc, Vì sao, Bằng chứng, Phần AI làm, Cần soi kỹ); AGENTS.md; README <=5 lệnh. |
| PR-02 | Phát hành & ZIP | Tag v1.0 trước hạn; ZIP loại .env, node_modules, dữ liệu thật, bí mật. |
| PR-03 | Dữ liệu & Card (M5) | Script sinh dữ liệu + seed tái lập (hoặc nguồn hợp lệ) và data card. |
| PR-04 | Tài liệu & Kiểm thử (M3) | SRS, spec.md (bảng ví dụ/biên), >=15 test tự động commit trước khi code, >=1 thử nghiệm đồng thời/metamorphic tái lập, kiến trúc, đánh giá, hợp đồng chỉ số, hướng dẫn triển khai và sử dụng. |
| PR-05 | Quản trị & ROI (M6) | ho_so_quan_tri.md (~1 trang: rủi ro, lưu giữ/xóa/người xem/chủ sở hữu, công bằng, bản quyền, sự cố) và roi.md (ROI theo chi phí lỗi, tiêu chí dừng). |
| PR-06 | Hồ sơ nhóm & AI | Cam kết nhóm, >=4 biên bản, 3 nhật ký tuần, đánh giá chéo nộp riêng, docs/khai_bao_ai.md; không bịa lịch sử. |
| PR-07 | Video dự phòng | Video demo 3–5 phút có phụ đề. |
| PR-08 | Bảo vệ đồ án | <=10 slide và 10 câu hỏi dự kiến gắn bằng chứng; cả 4 thành viên giải thích được sản phẩm. |

## 11. Quyết định triển khai và các mục cần xác nhận

| Mã QĐ | Nội dung cần chốt | Mốc thời gian |
| --- | --- | --- |
| OD-01 | Đã áp dụng PDF tối đa 2 MB, 30 trang; văn bản CV tối đa 20.000 ký tự. Giới hạn mô hình được kiểm tra riêng, không thay bằng cắt mất dữ kiện mà không thông báo. | Theo cấu hình hiện hành; rà soát trước nghiệm thu |
| OD-02 | Đã áp dụng xác nhận ghi hết hạn sau 300 giây; ràng buộc người dùng, phiên, thao tác và tham số. Đơn đã gửi được tra cứu khi thử lại hợp lệ. | Theo cấu hình hiện hành; rà soát trước nghiệm thu |
| OD-03 | Thời gian chờ lời gọi Ollama hiện là 60 giây. Độ trễ nghiệm thu phải được đo và báo theo máy, mô hình và cấu hình thực tế. | Theo cấu hình hiện hành; rà soát trước nghiệm thu |
| OD-04 | Chính sách lưu giữ/xóa chính thức tiếp tục được xác nhận trong hồ sơ quản trị; không suy ra thời hạn từ dữ liệu thử. | Cần xác nhận trước vận hành chính thức |
| OD-05 | Cấu hình phân tích dùng chi phí 5×FN+FP. Ngưỡng triển khai của checkpoint là 0,302242; không coi điểm OOF khác là bằng chứng của ngưỡng này. | Theo cấu hình hiện hành; rà soát trước nghiệm thu |
| OD-06 | Cấu hình nghiên cứu: bge-m3:latest, qwen3.5:9b (cờ runtime Ollama khóa trong official_run_config.json: OLLAMA_CONTEXT_LENGTH=4096, OLLAMA_NUM_PARALLEL=1, OLLAMA_MAX_LOADED_MODELS=2, OLLAMA_FLASH_ATTENTION=1, OLLAMA_KV_CACHE_TYPE=q8_0); mô hình phân loại scikit-learn 1.9.1. LoRA cần mô hình nền BAAI/bge-reranker-v2-m3 và adapter đã xác minh. Phải ghi runtime/digest khi đo. | Theo cấu hình hiện hành; rà soát trước nghiệm thu |
| OD-07 | Dùng bằng chứng đáp ứng điều kiện bắt buộc để chấm cặp hồ sơ–tin. Ba nhóm ngành giữ riêng, mỗi nhóm 10 hồ sơ; nhãn giới tính mô phỏng chỉ dùng đánh giá. Ca thay nội dung phải rà lại. | Theo cấu hình hiện hành; rà soát trước nghiệm thu |
| OD-08 | Đã đồng bộ UR 01–UR 05 với URD v1.0 và các tiêu chí hiện hành; bảng trạng thái thực hiện nằm tại mục 12.4. | Theo cấu hình hiện hành; rà soát trước nghiệm thu |
| OD-09 | Đã chốt mã học phần CSE3051, mã nhóm CK08 và danh sách 4 thành viên (A: Lê Thế Trung – 23110229; B: Trần Quân – 24110262; C: Đào Phương Linh – 23110186; D: Chử Đình Huy – 24110234); còn ngày nộp chính thức. | Trước rà soát cuối |
| OD-10 | Đã áp dụng ba vai trò tài khoản student/reviewer/admin. Chuyên viên và lãnh đạo chưa có loại tài khoản độc lập. | Theo cấu hình hiện hành; rà soát trước nghiệm thu |
| OD-11 | Đã có công cụ sao lưu, kiểm tra toàn vẹn và phục hồi cùng kiểm thử. Chu kỳ sao lưu vận hành và người chịu trách nhiệm cần được phê duyệt trước triển khai chính thức. | Cần xác nhận trước vận hành chính thức |
| OD-12 | Mỗi đợt phải khai báo đối tượng, định nghĩa có việc, mốc, hạn và múi giờ; hệ thống khóa danh sách đối tượng khi mở đợt. | Theo cấu hình hiện hành; rà soát trước nghiệm thu |

## 12. Tài liệu tham khảo, Thuật ngữ và Kiểm soát thay đổi

### 12.1. Tài liệu tham khảo

- URD_CSE3051_CK08_v1.0.docx, các nhu cầu UR 01 đến UR 05; bản Markdown đồng bộ tại docs/urd.md.

- Đề thi kết thúc học phần CSE3051 · CK08 trang 12–13 và khung kỹ thuật tại mục III.

### 12.2. Thuật ngữ

- CV / JD là hồ sơ năng lực / mô tả vị trí tuyển dụng mô phỏng.

- RAG: Hỏi đáp tăng cường truy xuất.

- Recall@3: Tỷ lệ câu chuẩn có nguồn đúng trong top 3 trên tổng câu chuẩn trả lời được.

- FN là tin lừa đảo lọt sàng lọc. FP là tin hợp lệ bị giữ. TTL là thời gian hiệu lực của phiên xác nhận.

### 12.3. Kiểm soát thay đổi

| Phiên bản | Ngày | Người soạn / vai trò | Tóm tắt |
| --- | --- | --- | --- |
| 0.1 | 23⁠/⁠11⁠/⁠2026 | Nhóm thực hiện dự án | Khởi tạo và hiệu đính bản nháp SRS theo rubric M1–M9 |
| 0.2 | 24⁠/⁠11⁠/⁠2026 | Nhóm thực hiện dự án | Đồng bộ UR 01–UR 05. Bổ sung cách chọn ngưỡng từ chối RAG. |
| 0.3 | 05⁠/⁠12⁠/⁠2026 | Nhóm thực hiện dự án | Bổ sung kế hoạch kiểm thử hỏi đáp, cách chọn ngưỡng và phân biệt các danh mục dữ liệu của giai đoạn phát triển. |
| 0.4 | 11/12/2026 | Nhóm thực hiện dự án | Đồng bộ tài khoản/mật khẩu, hồ sơ CV theo phiên bản, ba vai trò tài khoản, RAG đa nguồn, phân loại tin tiếng Việt, ngưỡng và phiên bản dữ liệu; tách tiêu chí nghiệm thu với bằng chứng hiện có; bỏ nhãn phân công cá nhân khỏi đặc tả sản phẩm. |
| 1.0 | 16/12/2026 | Nhóm thực hiện dự án (Vai C chủ trì đồng bộ v1.0) | Phát hành phiên bản chính thức 1.0 trên nền v0.4 và dữ liệu rà soát 07–16/12/2026: điền danh sách thành viên A–D tại OD-09, đồng bộ quy tắc 4 cột dung sai 0 (FR-02/FR-16/TC-03), cơ chế RAG v2 đa nguồn & lọc CV (FR-04/NFR-02/NFR-03), phân biệt 14 ca kịch bản/26 tin công khai trong 320 tin dev (TC-16) và cập nhật đầy đủ số đo thực tế đến commit 9cbfec9 tại mục 12.4. |

### 12.4. Trạng thái thực hiện và giới hạn bằng chứng

Ứng dụng. Đã có luồng tài khoản/mật khẩu, đổi mật khẩu, nhập và cập nhật CV theo phiên bản, chỉnh thông tin trích xuất, quản lý tin theo phiên bản, nháp và gửi đơn có xác nhận, khảo sát, báo cáo, nhật ký, bộ đếm token và công cụ sao lưu/phục hồi. Kiểm thử tự động nội bộ mới nhất trên nhánh feat/ck08-a-integration-20261210 (commit 9cbfec9) ghi nhận 209 passed, 18 subtests passed (pytest) và 8/8 passed (test_chat_ui.js); đây là bằng chứng chức năng, không thay phép nghiệm thu chất lượng AI.

Gợi ý. Baseline dùng bge-m3:latest, ngưỡng cosine 0,65 (chọn từ bảng quét dev 4 cột theo dung sai 0: hòa 49 lượt đúng với ngưỡng 0,63–0,64 nhưng giảm gợi ý lệch từ 69 xuống 63). Báo cáo dev gốc ghi 49/150 gợi ý phù hợp (32,67%; 49/134 = 36,57% trên lượt có tin; 22 chưa đủ thông tin; 16 trống), chưa đạt mục tiêu 105/150. Lượt chạy giữ riêng 30 hồ sơ (holdout-2026-12-09-t065) đã xuất 133/150 vị trí có gợi ý trên 29/30 hồ sơ (17 trống; 88 grounded, 42 insufficient_evidence, 3 unavailable) và đang chờ chấm mù độc lập điểm UR 01 cùng độ lệch công bằng UR 05. Trên bảng đối chiếu 14 phương án dev hiệu chỉnh 10/12 (147 cặp mới/đổi nội dung kết hợp nhãn gốc), mức cao nhất đạt 42/150 (28,00%) ở qwen_fit_ge2_elig (Top-15) và hybrid_ce045_plus_qwen (Top-30); chỉ số 44/64 = 68,75% của một thử nghiệm sớm chỉ tính trên các cặp đã chấm, không phải kết quả trên 150 vị trí.

Xếp hạng lại. Đã bổ sung khả năng nạp adapter LoRA có kiểm mã băm và mô hình nền BAAI/bge-reranker-v2-m3 cục bộ. Trên tập 220 cặp dev gốc, ROC-AUC đạt 0,7453 (zero-shot) và 0,7650 (LoRA 5-fold OOF); khi ghép đánh giá 147 cặp hiệu chỉnh trên 150 vị trí dev, ce_lora_ge045 đạt 32/150 (Top-15) và 34/150 (Top-30), ce_lora_ge055 đạt 28/150 (Top-15) và 30/150 (Top-30), còn hai cấu hình ce_zeroshot_top5 và ce_lora_ge050 còn thiếu ánh xạ cặp đầy đủ. Chưa kiểm chứng suy luận LoRA trên máy tích hợp cuối và chưa tái hiện cấu hình Qwen strict khi thiếu mã nguồn tương ứng.

Sàng lọc. Đã nối checkpoint ck08-m9-vi-clean-word-v2 (SHA-256 285253b8...4a88b3c6) với schema tin của API và kiểm chứng nạp trọng số tại ngưỡng vận hành 0,302242. Trên 320 tin phát triển OOF 5-fold (ROC-AUC 0,9767; PR-AUC 0,9097), ngưỡng 0,334857 đạt chặn 36/40 (90,0%) và báo nhầm 14/280 (5,0%, chi phí 34), trong khi ngưỡng trung vị nested CV đang khóa trên web là 0,302242 cho chặn 36/40 (90,0%) và báo nhầm 21/280 (7,5%, passes_ur02 = false). Vì cả 320 tin (280 hợp lệ, 14 kịch bản mô phỏng M9 và 26 tin nguồn công khai gắn nhãn rủi ro) đều đã tham gia OOF, các số này không chứng minh ngưỡng triển khai đã đạt trên tập nghiệm thu độc lập 300 tin (20 lừa đảo + 280 hợp lệ) của TC-16.

Hỏi đáp. Đã nối RAG v2 (qwen3.5:9b + bge-m3:latest, ngưỡng 0,50, lọc bỏ kind='cv', làm sạch tên biến nội bộ, top_k_synthesis = 5 khi tổng hợp đa nguồn và xuất 3 đoạn đầu đo Recall@3). Sau bộ thử 35 câu lịch sử (2 đoạn JD, 35/35), nhóm chạy kiểm tra hồi quy trên bộ mở rộng 100 câu (62 trong phạm vi, 38 ngoài phạm vi) trên 5 đoạn tài liệu ngắn (4 JD và 1 Thông báo): lượt 15/12 đạt 78/100 nghiêm ngặt (42/62 đúng, 36/38 từ chối, còn 7 câu lộ biến kỹ thuật và sai ở T32, T65, T94); lượt 16/12 đạt 58/62 (93,55%) câu trong phạm vi đúng rõ ràng (tách riêng 1 ca đa nghĩa đề gốc M7-T18 và 3 ca từ chối nhầm T48, T49, T69), 38/38 (100%) từ chối đúng, 0/100 rò rỉ CV, 0/100 lộ biến kỹ thuật, 8/8 chặn tiêm nhiễm + 2/2 câu hợp lệ qua (tổng 106.693 token gồm 100.150 prompt + 6.543 completion, thời gian chạy 100 câu và 10 ca lọc an toàn là 761,58 giây); Recall@3 (all_hit) đạt 52/53 (98,11%) trên nhóm <= 3 nguồn (53/54 = 98,15% nếu tính M7-T73 = [6]; 42/42 đơn nguồn; 52/62 = 83,87% toàn bộ 62 câu; 62/62 any_hit). Tối 16/12 (commit 9cbfec9), kiểm chứng lại 5 ca trọng tâm cho kết quả M7-T18 (đề mới "đúng 8 tuần", citations [3]) và M7-T56 (citations [5, 4, 6, 3]) đạt sạch cùng T32, T65, T94. Giới hạn: bộ 100 câu trên 5 đoạn ngắn là chạy lại hồi quy sau sửa lỗi, chưa thay thế tập nghiệm thu giữ riêng độc lập trên kho quy mô lớn.

Bàn giao. Nhánh feat/ck08-a-integration-20261210 (commit 9cbfec9, PR #3) đã sẵn sàng hợp nhất vào main với bộ kiểm thử tự động đạt trong môi trường phát triển. CI, quyền duyệt, ghi nhận ngày nộp chính thức tại OD-09 và gắn tag v1.0 thực tế trên GitHub vẫn là điều kiện cần hoàn tất trước khi tuyên bố phát hành bản dựng cuối.
