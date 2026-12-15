# Cấu hình mô hình của bản tích hợp, 11/12/2026

Nguồn trọng số: gói `CK08_Vai_B_Final_Clean_2026-12-10`. Không nhập dữ liệu CV thật, cơ sở dữ liệu vận hành hoặc khóa vào kho mã.

## Trọng số và khả năng tái lập

`models/ck08-20261210` chứa checkpoint phân loại tin tiếng Việt và adapter/tokenizer LoRA đã bàn giao. `ck08/b_artifacts.json` ghi SHA-256 của từng tệp; `ck08/m9_manifest.json` giữ nguyên số đo và ngưỡng do bên bàn giao cung cấp. Có thể kiểm/nhập lại đúng các tệp bằng `python -m scripts.import_b_artifacts <thu_muc_goi_ban_giao>`; tệp sai mã băm bị từ chối trước khi ghi.

Mô hình phân loại được kiểm hash trước khi gọi joblib. Dùng `requirements-ai.lock`, trong đó scikit-learn được khóa đúng 1.9.1. Ngưỡng triển khai là **0,302242**, đúng checkpoint. Mốc **0,334857** trong bảng OOF là cấu hình phân tích khác; chưa có căn cứ đồng nhất kết quả của hai mức này.

Schema phí `yes/no/unknown` của API được chuyển đúng sang cờ mô hình. Phụ cấp có cấu trúc không bị bỏ mất. API lưu điểm, ngưỡng, model_id và mã dấu hiệu đã kiểm tra; giao diện hiển thị lời diễn giải thay cho tên mã kỹ thuật. Dấu hiệu không được biến thành điểm cộng tùy ý.

## Gợi ý và LoRA

Baseline dùng BGE-M3 với ngưỡng cosine **0,65**. RAG dùng ngưỡng riêng **0,50**; các ngưỡng này có mục đích khác nhau.

Để bật adapter, truyền đồng thời `--lora-adapter models/ck08-20261210/bge_reranker_v2_m3_lora` và `--reranker-base <thu_muc_mo_hinh_nen_cuc_bo>`. Cần môi trường có PyTorch, Transformers và PEFT tương thích với adapter PEFT 0.22.0. Các thư viện này và trọng số nền chưa được cài/tải trong lượt tích hợp; không có tuyên bố đã chạy LoRA thật trên máy này. Không tự tải mô hình, mã tùy biến hoặc thay nhà cung cấp.

Adapter áp dụng cho `BAAI/bge-reranker-v2-m3`, `SEQ_CLS`. Bộ nạp dùng API mô hình nền và PEFT theo [tài liệu Transformers](https://huggingface.co/docs/transformers/model_doc/auto) và [tài liệu PEFT](https://huggingface.co/docs/peft/package_reference/peft_model), chỉ đọc tệp cục bộ, không tin mã từ xa. Trọng số nền phải được người vận hành xác nhận nguồn và phiên bản trước khi bật.

Quy trình tùy chọn lấy tối đa 30 ứng viên đã qua ngưỡng cosine rồi xếp hạng bằng adapter; trả tối đa năm kết quả. Điểm cosine giữ nguyên ý nghĩa và không bị ghi đè bởi điểm LoRA. Chế độ này cần được đo riêng. Gói bàn giao không có mã tái hiện đủ chính sách `qwen_strict_fit3_elig`; triển khai này không được báo là đã tái hiện chính sách đó.

## Hỏi đáp

`app.run --local-ai` dùng RAG v2: chia đoạn theo ranh giới tự nhiên, truy xuất tối đa ba đoạn, sinh đa nguồn và kiểm chứng lần hai. Tên mô hình được truyền rõ cho cả hai lượt. Chỉ JD và nguồn được phép dùng tham gia; CV bị loại. Mã đoạn được ánh xạ về tài liệu/phiên bản có thật và đoạn trích được kiểm nguyên văn trước khi trả API. Lỗi dịch vụ được báo không sẵn sàng, thiếu căn cứ thì từ chối.

Giao diện vẫn cung cấp lớp `LocalOllamaAI` và adapter module tương thích với nhánh bàn giao trước; điểm khởi động sản phẩm là `python -m app.run`. Không đưa các ca mẫu của bộ kiểm thử vào luồng sử dụng thường.

## Giới hạn số liệu

Kết quả dev gốc 49/150 chưa đạt tiêu chí 105/150. Tỷ lệ 44/64 ở một cấu hình thử nghiệm chỉ tính trên cặp có nhãn, không thay mẫu số 150. Bộ hỏi đáp 35 câu đã được người kiểm thử xác nhận, nhưng kho thử hai đoạn JD chưa chứng minh tìm kiếm trên kho quy chế lớn. OOF/nested của bộ 320 tin không được tự gọi là phép nghiệm thu độc lập 300 tin. Xem URD/SRS v0.4 để đối chiếu mục tiêu và trạng thái.
