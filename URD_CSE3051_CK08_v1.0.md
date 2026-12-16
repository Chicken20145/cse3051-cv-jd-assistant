# Yêu cầu người dùng

Kết nối thực tập và việc làm sinh viên và doanh nghiệp

CSE3051, Chủ đề CK08, Phiên bản 1.0, 16/12/2026

Trung tâm hỗ trợ sinh viên tiếp nhận tin tuyển dụng và thực tập mỗi học kỳ. Sinh viên cần tìm được vị trí phù hợp trong số các tin đó. Nhà trường cần một cách tính tỷ lệ việc làm thống nhất để phục vụ báo cáo kiểm định.

## 1. Phạm vi và người dùng

Hệ thống hỗ trợ sinh viên quản lý hồ sơ, tìm việc, tra cứu thông tin thực tập và gửi đơn trong phạm vi cổng nội bộ. Nhà tuyển dụng quản lý tin và nhận đơn của ứng viên. Quản trị viên kiểm duyệt tin, quản lý khảo sát và xem báo cáo. Dữ liệu đánh giá được quản lý riêng với dữ liệu vận hành.

| Vai trò | Nhu cầu chính |
| --- | --- |
| Sinh viên | Tìm vị trí phù hợp với năng lực, biết lý do được gợi ý, tra cứu hỏi đáp có trích dẫn mục tài liệu nguồn và chủ động gửi hồ sơ. |
| Nhà tuyển dụng | Đưa tin tuyển dụng vào quy trình kiểm tra và nhận hồ sơ sinh viên gửi qua cổng. |
| Quản trị viên | Kiểm duyệt và công bố tin; quản lý khảo sát, báo cáo tổng hợp và nhật ký. |
| Người đọc báo cáo | Sử dụng báo cáo tổng hợp do người có quyền cung cấp. Phiên bản hiện hành chưa có tài khoản lãnh đạo riêng. |

## 2. Luồng nghiệp vụ chính

Đăng tin. Doanh nghiệp lưu nháp hoặc nộp tin. Cổng sàng lọc dấu hiệu lừa đảo, sau đó quản trị viên quyết định công bố. Doanh nghiệp có thể mở lại tin đã lưu sau khi cổng hoạt động trở lại.

Tìm việc và ứng tuyển. Sinh viên tải CV dạng PDF có lớp chữ hoặc nhập văn bản. Hệ thống phân tích để điền kỹ năng, kinh nghiệm, ngành học và định hướng; sinh viên được xem, sửa và lưu thông tin trước khi nhận gợi ý. Trang tìm việc hiển thị thông tin hồ sơ tóm tắt bên cạnh các vị trí phù hợp. Trang hồ sơ phục vụ nhập, cập nhật và quản lý phiên bản CV. Đơn chỉ được gửi khi sinh viên kiểm tra hồ sơ, bên nhận và xác nhận thao tác.

Theo dõi kết quả. Nhà trường tổng hợp khảo sát để báo cáo việc làm và đánh giá chất lượng gợi ý giữa các nhóm ngành và giới trên cùng bộ hồ sơ thử.

## 3. Yêu cầu người dùng bắt buộc

### UR 01  Gợi ý vị trí phù hợp

Sinh viên nhận danh sách vị trí phù hợp từ hồ sơ năng lực trên danh mục tin được xác nhận hợp lệ, được duyệt công bố và còn hạn. Đề CK08 F1 yêu cầu dùng nhúng ngữ nghĩa. Mỗi gợi ý có tên vị trí, doanh nghiệp và lý do đối chiếu được với hồ sơ và tin.

Khi hồ sơ thiếu dữ liệu. Hồ sơ cần ít nhất một kỹ năng hoặc kinh nghiệm chuyên môn và một thông tin định hướng (ngành học hoặc lĩnh vực quan tâm). Nếu thiếu, cổng liệt kê mục cần bổ sung và chưa xếp hạng. Khi hồ sơ đủ dữ liệu nhưng chưa có vị trí phù hợp, cổng hiển thị thông báo tương ứng.

### UR 02  Kiểm tra tin trước khi đăng

Nhà tuyển dụng nhập các thông tin tại mục 6.1. Quản trị viên xem điểm rủi ro, dấu hiệu được ghi nhận và nội dung tin trước khi quyết định công bố. Điểm rủi ro chỉ hỗ trợ kiểm duyệt, không phải kết luận pháp lý về tổ chức hoặc cá nhân.

#### Duyệt đăng và khôi phục tin

Quyền duyệt. Tin mới nộp ở trạng thái Chờ sàng lọc. Kết quả hợp lệ chuyển tin sang Chờ duyệt hoặc Giữ để rà soát. Khi chưa có kết quả sàng lọc, tin tiếp tục chờ và chưa được công bố. Quản trị viên có thể yêu cầu bổ sung, từ chối hoặc xác nhận báo nhầm có lý do. Mỗi bản sửa phải được sàng lọc và duyệt lại.

Sửa tin đã đăng. Trong lúc bản sửa chờ sàng lọc hoặc duyệt, sinh viên vẫn xem được bản đã duyệt còn hiệu lực. Khi quản trị viên duyệt bản sửa, bản mới thay bản cũ trên cùng tin. Nếu bản sửa bị từ chối, bản đã duyệt tiếp tục hiển thị đến khi hết hạn hoặc được gỡ.

Lưu và phục hồi. Hệ thống chỉ xác nhận sau khi dữ liệu đã được ghi. Khi khởi động lại, tin và trạng thái đã lưu phải được giữ nguyên. Công cụ sao lưu, kiểm tra toàn vẹn và phục hồi được cung cấp cho người vận hành. Việc phục hồi từ bản sao phải ghi rõ thời điểm và phạm vi dữ liệu phục hồi; không cam kết không mất dữ liệu sau thời điểm sao lưu.

### UR 03  Gửi hồ sơ theo quyết định của sinh viên

Sinh viên xem hồ sơ sẽ gửi và bên nhận, sau đó xác nhận gửi đơn cho tin còn mở. Lưu bản nháp không tạo đơn đã gửi. Hệ thống không gửi hồ sơ ra email hoặc dịch vụ tuyển dụng bên ngoài.

Gửi thành công. Đơn xuất hiện trong danh sách của đúng doanh nghiệp nhận. Sinh viên thấy trạng thái “Đã gửi hồ sơ”, mã ứng tuyển, vị trí, doanh nghiệp và thời điểm gửi. Doanh nghiệp quyết định kết quả tuyển dụng.

Khi chưa lưu đơn. Cổng báo chưa gửi và cho phép thử lại. Doanh nghiệp chưa thấy đơn.

Gửi lại sau mất mạng. Nếu cổng đã lưu đơn trước khi sinh viên mất mạng, lần bấm gửi lại của cùng sinh viên cho cùng vị trí trả về mã đơn và thời điểm gửi ban đầu. Doanh nghiệp chỉ thấy một đơn.

### UR 04  Báo cáo tỷ lệ việc làm

Quản trị viên tạo đợt khảo sát với danh sách đối tượng, mốc ghi nhận tình trạng việc làm và hạn phản hồi. Báo cáo tổng hợp theo từng đợt, nêu số có việc, số chưa có việc, số chưa xác định, số chưa phản hồi và các tỷ lệ có định nghĩa rõ ràng. Có thể xuất CSV tổng hợp không kèm thông tin nhận diện sinh viên.

### UR 05  Đo công bằng của gợi ý

Nhà trường xem chất lượng gợi ý của từng nhóm ngành học và từng nhóm giới tính trên cùng một bộ hồ sơ thử (CK08 F5). Báo cáo nêu số hồ sơ, số gợi ý đúng, tỷ lệ đúng và chênh lệch theo từng chiều. Giới tính và quê quán bị loại khỏi đầu vào gợi ý. Nhãn giới tính được dùng để đo công bằng.

## 4. Ràng buộc quản trị

Đề xếp CK08 ở mức rủi ro cao vì gợi ý có thể ảnh hưởng đến cơ hội việc làm. Cổng giải thích từng gợi ý và chỉ chuyển hồ sơ khi sinh viên đồng ý và bấm gửi.

## 5. Tiêu chí nghiệm thu

| Yêu cầu | Tiêu chí | Mức tối thiểu |
| --- | --- | --- |
| UR 01<br>Gợi ý | Tỷ lệ gợi ý đúng trong năm vị trí đầu, chấm tay trên 30 hồ sơ. | ≥ 70%<br>≥ 105/150 lượt |
| UR 02<br>Sàng lọc tin | Đo trước duyệt. Thử khôi phục tin chờ duyệt và công bố bản sửa. | Chặn ≥ 90%<br>Báo nhầm ≤ 5% |
| UR 03<br>Ứng tuyển | Kiểm gửi ở hai phía, chưa bấm gửi, lỗi lưu và gửi lại sau mất mạng. | 0 hồ sơ khi chưa bấm<br>1 đơn khi gửi lại |
| UR 04<br>Việc làm | Đối chiếu hai lần gửi cùng ngày, gửi sau hạn, chưa rõ việc làm và mẫu số 0. | Có hợp đồng chỉ số<br>Khớp tính tay |
| UR 05<br>Công bằng | Đo chênh lệch chất lượng gợi ý theo ngành và giới trên cùng bộ thử. | ≤ 5 điểm phần trăm mỗi chiều |

Các mức nghiệm thu dưới đây được giữ làm yêu cầu đánh giá. Kết quả thử nghiệm, đánh giá chéo và số đo trên tập giữ riêng phải được báo riêng; việc có chức năng hoặc có dữ liệu không đồng nghĩa đã đạt mức nghiệm thu.

### UR 01  Tỷ lệ gợi ý đúng trong năm vị trí đầu

Cách tính. Tỷ lệ đúng = tổng số gợi ý phù hợp trong năm vị trí đầu, cộng theo từng hồ sơ ÷ (30 × 5) × 100%. Một vị trí chỉ tính đúng một lần cho mỗi hồ sơ. Lượt trống hoặc lặp được tính là chưa đúng. Ngưỡng 70% tương ứng ít nhất 105 trong 150 lượt gợi ý.

Cách chấm. Khóa 30 hồ sơ đủ dữ liệu và danh mục tin trước khi chạy. Người đánh giá đối chiếu từng cặp hồ sơ–tin theo điều kiện bắt buộc và bằng chứng chuyên môn. Ghi riêng năm nhóm: Phù hợp, Chưa phù hợp, Chưa đủ thông tin, Chờ chấm và Vị trí trống. Chỉ nhãn Phù hợp được cộng điểm. Chờ chấm biểu thị công việc chưa hoàn tất, không được diễn giải thành kết luận không phù hợp. Nhãn rủi ro của tin độc lập với nhãn phù hợp của cặp hồ sơ–tin.

#### Quản lý bộ hồ sơ chạy năm vị trí đầu

Trước khi chạy. Có thể thêm hồ sơ và tin vào bộ dữ liệu mô phỏng trước khi khóa bộ thử. Trước khi đo UR 01, tách sạch danh mục tin để chỉ đưa các tin được xác nhận hợp lệ, được duyệt công bố và còn hạn vào danh mục gợi ý (loại các tin bị giữ rà soát ở UR 02), đồng thời mở rộng quy mô danh mục tin hợp lệ đủ phủ các nhóm ngành nhằm tránh trần điểm thấp do thiếu tin trên mẫu số 5 × n. Với lần nghiệm thu UR 01, mỗi lần chạy khóa danh sách 30 hồ sơ đủ dữ liệu và danh mục tin hợp lệ trước khi chấm. Chọn có đại diện ngành và giới dự kiến so sánh. Báo riêng số hồ sơ thiếu dữ liệu hoặc thiếu nhãn nhóm.

Khi bổ sung sau khi đã khóa. Tạo phiên bản bộ thử và lần chạy mới. Báo cáo mỗi lần ghi mã lần chạy, thời điểm chạy, phiên bản và số lượng hồ sơ, danh mục tin được dùng, số gợi ý đúng, mẫu số và tỷ lệ. Lần đang chạy dùng danh sách đã khóa. Mỗi lần có báo cáo riêng.

Ví dụ. Lượt nghiệm thu 1 sử dụng 30 hồ sơ, mẫu số là 150 vị trí. Nếu kiểm tra mở rộng với 35 hồ sơ, lượt 2 có mẫu số 175 vị trí. Hai lượt có báo cáo và phiên bản riêng; kết quả mở rộng không thay mẫu số của lượt nghiệm thu đã khóa.

### UR 02  Tỷ lệ chặn và tỷ lệ báo nhầm

Tỷ lệ chặn. Số tin có nhãn lừa đảo bị giữ trước khi đăng ÷ tổng số tin có nhãn lừa đảo trong bộ thử × 100%. Mức đạt ≥ 90%, tức ít nhất 18/20 tin nếu giữ đủ 20 tin lừa đảo để nghiệm thu.

Tỷ lệ báo nhầm. Số tin có nhãn hợp lệ bị giữ trước khi đăng ÷ tổng số tin có nhãn hợp lệ trong bộ thử × 100%. Mức đạt ≤ 5%, tức tối đa 14/280 tin nếu cả 280 tin còn lại được xác nhận nhãn hợp lệ.

Đếm kết quả sàng lọc trước khi quản trị viên rà soát. Công bố số bị giữ và tổng số tin theo từng nhãn.

Thử gián đoạn. Ghi nhận mã tin ở trạng thái “Chờ duyệt”, rồi ngắt và khởi động lại cổng. Tin khôi phục đúng mã, nội dung và trạng thái, chỉ có một bản tin theo mã đã lưu. Sau khi quản trị viên duyệt, sinh viên mới xem được tin.

Thử sửa tin đã đăng. Nộp bản sửa của một tin còn hiệu lực và kiểm tra sinh viên vẫn thấy bản cũ khi bản sửa chờ duyệt. Nếu duyệt, cùng mã tin hiển thị bản mới. Nếu từ chối, bản cũ vẫn hiển thị.

### UR 03  Gửi lại sau khi mất mạng

Ngắt kết nối sau khi cổng lưu đơn và trước khi sinh viên thấy xác nhận. Sau khi kết nối lại, sinh viên bấm gửi và nhận đúng mã đơn cùng thời điểm gửi ban đầu. Danh sách của doanh nghiệp có đúng một đơn cho vị trí đó từ sinh viên này. Nếu lần đầu chưa lưu đơn, lần gửi lại thành công tạo một đơn.

### UR 04  Hợp đồng chỉ số việc làm

Báo cáo được tính theo khóa tốt nghiệp và đợt khảo sát. Người tạo đợt phải khai báo đối tượng, định nghĩa có việc, mốc ghi nhận, hạn nhận và múi giờ. Danh sách đối tượng được khóa khi mở đợt, làm căn cứ tính tỷ lệ phản hồi.

Gửi nhiều lần trong một đợt. Với cùng mã sinh viên và cùng đợt khảo sát, tính đúng một phản hồi. Dùng ngày giờ cổng nhận để lọc các bản gửi trước hoặc đúng hạn. Trong các bản hợp lệ còn lại, chọn bản có số thứ tự nhận lớn nhất. Cổng cấp số thứ tự tăng dần cho mỗi phản hồi nhận được trong một đợt. Bản gửi muộn hoặc thiếu trạng thái việc làm hợp lệ không thay bản đủ điều kiện trước đó.

Ví dụ. Cổng ghi cùng thời điểm 09:15:30 trước hạn cho bản số 11 “Chưa có việc” và bản số 12 “Có việc”. Nếu bản số 13 đến sau hạn, báo cáo tính một người “Có việc” theo bản số 12.

Tỷ lệ việc làm. Số sinh viên có việc tại mốc khảo sát ÷ số sinh viên có phản hồi hợp lệ xác định được tình trạng việc làm tại mốc đó × 100%. Khi mẫu số bằng 0, hiển thị “Chưa đủ dữ liệu”.

Tỷ lệ phản hồi hợp lệ. Số sinh viên có phản hồi hợp lệ xác định được tình trạng ÷ tổng số sinh viên thuộc đối tượng khảo sát × 100%. Báo riêng số chưa phản hồi và số đã phản hồi nhưng chưa xác định tình trạng.

### UR 05  Chênh lệch chất lượng giữa các nhóm

Cách tính. Với nhóm có n hồ sơ, tỷ lệ đúng = số gợi ý phù hợp ÷ (5 × n) × 100%. Tính chênh lệch bằng tỷ lệ nhóm cao nhất trừ tỷ lệ nhóm thấp nhất, riêng cho ngành và cho giới. Ví dụ, 74% trừ 70% bằng 4 điểm phần trăm. Cả hai chiều phải đạt ≤ 5 điểm phần trăm.

Quy mô mẫu. Tập giữ riêng có 30 hồ sơ đủ dữ liệu, gồm ba nhóm ngành, mỗi nhóm 10 hồ sơ; các nhãn giới tính mô phỏng được phân bố để đối chiếu. Mỗi nhóm cần ít nhất 10 hồ sơ để kết luận theo phương pháp đã chọn. Hồ sơ thiếu nhãn hoặc thiếu mẫu được báo riêng. Không tự chọn lại hồ sơ sau khi xem kết quả.

## 6. Dữ liệu mô phỏng

Bộ làm việc được chốt ở 62 hồ sơ mô phỏng và 320 tin tuyển dụng đã chuẩn hóa. Trong đó, 30 hồ sơ dùng phát triển, 30 hồ sơ giữ riêng để đánh giá gợi ý và công bằng, hai hồ sơ thiếu dữ liệu dùng kiểm tra ca biên (150 hồ sơ và 300 tin mô phỏng giữ riêng là quy mô mục tiêu kiểm chứng của toàn đồ án). Bộ làm việc 320 tin có 280 nhãn Hợp lệ và 40 ca rủi ro (14 kịch bản lừa đảo mô phỏng M9 và 26 tin nguồn công khai gắn nhãn rủi ro cần xác minh trước khi tách tập nghiệm thu). Bản gốc và bản hiệu chỉnh ngày 10/12/2026 là các phiên bản khác nhau, phải được nhận diện bằng mã băm; nhãn của cặp hồ sơ–tin bị thay nội dung phải được kiểm tra lại. Danh mục 277 tin thuộc lượt thử lịch sử đầu kỳ, không phải quy mô chuẩn của phiên bản hiện hành.

| Bộ dữ liệu | Thành phần và cách sử dụng |
| --- | --- |
| 320 tin tuyển dụng | Bộ làm việc gồm 280 nhãn Hợp lệ và 40 ca rủi ro (14 kịch bản lừa đảo mô phỏng và 26 tin nguồn công khai gắn nhãn rủi ro). Dùng cho phát triển, đánh giá chéo và kiểm tra tích hợp. Tập nghiệm thu độc lập 300 tin (20 tin lừa đảo mô phỏng + 280 tin hợp lệ) vẫn cần có bằng chứng tách biệt theo mục 6.2. |
| 62 hồ sơ mô phỏng | 30 hồ sơ phát triển, 30 hồ sơ giữ riêng, hai hồ sơ thiếu dữ liệu. Kỹ năng, kinh nghiệm, ngành học và định hướng là dữ liệu chuyên môn. Giới tính mô phỏng và nhóm đánh giá được lưu riêng, không tham gia xếp hạng. |
| Khảo sát việc làm | Mã sinh viên mô phỏng, khóa tốt nghiệp, đợt và mốc khảo sát, ngày giờ cổng nhận đến giây theo múi giờ dùng cho hạn khảo sát, số thứ tự nhận trong đợt và tình trạng có việc, chưa có việc hoặc chưa xác định. Bộ dữ liệu có cả người chưa phản hồi. |
| Tài liệu và câu hỏi hỏi đáp | Tài liệu nguồn có cấu trúc kèm các câu hỏi kiểm chứng: 5 câu thử ban đầu để thống nhất cách chấm; bộ thử 20 câu để chọn ngưỡng từ chối; bộ thử mở rộng 100 câu (62 câu trong phạm vi, 38 câu ngoài phạm vi) chạy hồi quy trên kho 5 đoạn tài liệu ngắn (4 JD và 1 Thông báo thực tập, loại hoàn toàn 2 CV); và bộ nghiệm thu giữ riêng độc lập có ít nhất 20 câu trả lời được cùng 10 câu ngoài phạm vi (có đáp án chuẩn, mã tài liệu, phiên bản, tên mục và đoạn căn cứ; tránh dùng lại câu hoặc chỉ đổi cách hỏi) để kiểm tra trả lời đúng, trích đúng mục, báo thiếu căn cứ và tính Recall@3. |

### 6.1  Đầu vào tin và nhãn sàng lọc

Doanh nghiệp nhập. Tên doanh nghiệp, tên vị trí, loại thực tập hoặc việc làm, mô tả công việc, yêu cầu, địa điểm hoặc hình thức làm việc, hạn ứng tuyển, kênh liên hệ và thông tin phí với lựa chọn có, không hoặc chưa rõ (nếu có phí, ghi nội dung và số tiền nếu biết). Khai báo riêng lương, phụ cấp và yêu cầu kinh nghiệm: lương và phụ cấp ghi số tiền hoặc khoảng tiền không âm (mức tối thiểu nhỏ hơn hoặc bằng mức tối đa) kèm đơn vị và kỳ trả nếu nguồn nêu, hoặc ghi Thỏa thuận / Không nêu khi thiếu số tiền; yêu cầu kinh nghiệm nhận một trong bốn giá trị Không yêu cầu, Ưu tiên, Bắt buộc hoặc Không nêu (kèm số tháng hoặc năm nếu có). Giá trị Không nêu được chấp nhận hợp lệ cho cả ba trường này. Doanh nghiệp có thể lưu nháp để bổ sung mục bắt buộc trước khi nộp.

Nhãn đánh giá sàng lọc. Tin mô phỏng có nhãn Hợp lệ hoặc Lừa đảo theo kịch bản đã quy định, kèm căn cứ và trạng thái rà soát. Các tình huống lừa đảo được tạo cho mục đích kiểm thử, không dùng để kết luận về doanh nghiệp có thật. Nhãn, lời bình người chấm và thông tin chia tập không được đưa vào nội dung đầu vào của mô hình.

Kết quả sàng lọc. Cổng trả “Qua sàng lọc” hoặc “Bị giữ để rà soát” kèm dấu hiệu phát hiện nếu có. Hai kết quả này dùng để chuyển bước xử lý. Tỷ lệ chặn và báo nhầm được tính bằng cách đối chiếu với nhãn nghiệm thu.

### 6.2  Bộ tin nghiệm thu

Phân biệt bộ làm việc và tập nghiệm thu. Mức 300 tin, gồm 20 kịch bản lừa đảo và 280 tin hợp lệ, là quy mô đối chứng giữ riêng của yêu cầu nghiệm thu. Bộ 320 tin hiện được dùng cho phát triển và đánh giá chéo; không tự coi kết quả trên toàn bộ 320 tin là kết quả của một tập giữ riêng 300 tin. Nếu chưa chứng minh được sự tách biệt dữ liệu, báo cáo ghi Chưa đủ bằng chứng nghiệm thu. Ngưỡng phải được khóa trước khi đo và gắn với đúng phiên bản mô hình.

## 7. Nguồn yêu cầu

Đề thi kết thúc học phần CSE3051, mục IV, chủ đề CK08, trang 12–13. Các yêu cầu UR 01 đến UR 05 tương ứng với F1 đến F5 của chủ đề.

## 8. Phạm vi phiên bản và trạng thái xác nhận

Phiên bản 1.0 (cập nhật 16/12/2026) ghi nhận đăng ký, đăng nhập và đổi mật khẩu; ba vai trò tài khoản là sinh viên, nhà tuyển dụng và quản trị viên. Người dùng chỉ tự chọn sinh viên hoặc nhà tuyển dụng khi đăng ký; tài khoản quản trị do người vận hành tạo. Thông tin trích từ CV là đề xuất để người dùng kiểm tra, không được tự bổ sung thành tích hoặc kỹ năng không có trong nguồn.

Chức năng đã được triển khai phải được đối chiếu với kiểm thử của phần mềm. Các mức 70% gợi ý đúng, chặn từ 90%, báo nhầm tối đa 5% và chênh lệch tối đa 5 điểm phần trăm là tiêu chí nghiệm thu, chưa phải tuyên bố hệ thống đã đạt. Tính đến 16/12/2026: (1) Gợi ý Top 5 (UR 01) trên tập phát triển 30 hồ sơ ở ngưỡng cosine 0,65 đạt 49/150 lượt phù hợp (32,67%; 49/134 = 36,57% trên lượt có tin), còn lượt chạy giữ riêng 30 hồ sơ (holdout-2026-12-09-t065) đã xuất 133/150 vị trí gợi ý trên 29/30 hồ sơ và đang chờ chấm mù độc lập để tính điểm UR 01 và công bằng UR 05; (2) Sàng lọc tin (UR 02) đạt 36/40 (90,0%) và báo nhầm 14/280 (5,0%) trên tập phát triển 5-fold OOF tại ngưỡng 0,334857, trong khi ngưỡng khóa vận hành trên web là 0,302242 (trung vị nested CV: chặn 36/40 = 90,0%, báo nhầm 21/280 = 7,5%), vẫn cần tách tập giữ riêng 300 tin độc lập; (3) Hỏi đáp (M7) đã đạt 35/35 trên bộ thử 35 câu lịch sử (2 đoạn JD), và trên lượt chạy lại hồi quy 100 câu (5 đoạn tài liệu ngắn, RAG v2) đạt 58/62 câu trong phạm vi đúng rõ ràng (tách riêng 1 ca đa nghĩa đề gốc M7-T18 đã được kiểm chứng đạt lại ở câu chữ mới cùng M7-T56 đủ trích dẫn), 38/38 câu ngoài phạm vi từ chối đúng, Recall@3 (all_hit) nhóm <= 3 nguồn đạt 52/53 (98,11%; hoặc 53/54 = 98,15% nếu tính M7-T73 một nguồn), 0/100 rò rỉ CV, 0/100 lộ tên biến kỹ thuật và 8/8 chặn tiêm nhiễm; phạm vi kho thử nhỏ nên chưa thay thế bằng chứng nghiệm thu giữ riêng trên kho quy mô lớn.
