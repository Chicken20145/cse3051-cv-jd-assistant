# Adapter xếp hạng CK08

Adapter LoRA bàn giao ngày 10/12/2026, dùng với BAAI/bge-reranker-v2-m3, tác vụ SEQ_CLS, PEFT 0.22.0, r=16, alpha=32. Các tệp cấu hình và trọng số được giữ nguyên, kiểm bằng ck08/b_artifacts.json.

Thư mục không có mô hình nền. Bộ nạp ck08/rerank.py chỉ dùng tệp cục bộ. Cần kiểm chứng suy luận và đo chất lượng theo đúng dữ liệu/cấu hình trước khi kết luận đạt nghiệm thu. Adapter này không thay thế mã chính sách Qwen strict còn thiếu trong gói bàn giao.
