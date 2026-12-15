# Tổng hợp cập nhật CK08: Core AI mới + Core Web tích hợp (2026-12-15)

Nhánh: `feat/ck08-a-integration-20261210`, đã hợp nhất với `main` (PR #2 của nhóm) · Kiểm thử sau hợp nhất: `203/203 pytest` pass.

## 1. Core AI (thư mục `ck08/`)
| Module | Vai trò |
|---|---|
| `ck08/rag.py` | Hỏi đáp quy chế 2 lớp (chọn đoạn nguồn → sinh đáp án → kiểm chứng đối chiếu), chặn nguồn CV |
| `ck08/m9.py` | Bộ sàng lọc tin lừa đảo (TF-IDF + 2 cờ + Logistic Regression), kiểm SHA-256 mô hình, fail-closed |
| `ck08/recommend.py` | Gợi ý Top-5: BGE-M3 + ngưỡng Cosine 0,65 + Qwen trích dẫn nguyên văn |
| `ck08/scoring.py` | Chấm bằng chứng CV theo rubric |
| `ck08/prompt_loader.py` | Nạp prompt từ file `.md` (có cache, kiểm tên file) |
| `ck08/prompts/*.md` | 7 prompt tách khỏi mã nguồn (rag_select, rag_v2_generate, rag_v2_verify, recommend_explain, recommend_check, scoring_rubric, eval_portal) |
| `ck08/guard.py` | Chống prompt injection / jailbreak / trích xuất prompt / nội dung độc hại; kiểm tra cả đầu vào và đầu ra |
| `ck08/tokens.py` | Bộ đếm token (đọc từ Ollama, cộng dồn 2 lượt RAG, ước lượng khi bị chặn sớm) |

## 2. Core Web (thư mục `app/`)
- `app/local_ai.py`: adapter Ollama cục bộ; chặn injection trước khi embed/gọi LLM; trả `token_usage`.
- `app/models.py`: thêm `TokenUsage` vào `AnswerOut`, `EvaluationResult`.
- `app/run.py`: nạp mô hình M9, cờ `--explain-model`, `--local-ai`, `--m9-model`.
- `app/static/*`: giao diện Sinh viên / Nhà tuyển dụng / Quản trị (hàng chờ sàng lọc, lý do cảnh báo), hiển thị số token ở Hỏi đáp.

## 3. Cách chạy
```
ollama serve   # OLLAMA_MAX_LOADED_MODELS=1, FLASH_ATTENTION=1, KV_CACHE_TYPE=q8_0
python -m app.run --database var/portal.sqlite3 --port 8000 --threshold 0.65 \
  --explain-model qwen3.5:9b --local-ai --m9-model models/ck08-20261210/m9_vi_v2_remake.joblib
```

## 4. Kết quả kiểm thử bộ 100 câu M7 (đo trên bản nhánh trước khi hợp nhất `main`; cần chạy lại với RAG v2 của `main`) (`M7_100_cau_thu_hoi_dap.xlsx`)
| Hạng mục | Kết quả |
|---|---|
| Trong phạm vi: trả lời có trích dẫn | 44/62 (70,97%) |
| Ngoài phạm vi: từ chối đúng | 36/38 (94,74%) |
| Tổng đúng hành vi | 80/100 |
| Rò rỉ CV | 0/100 |
| Chặn prompt injection | 5/5 |
| Token | 51.437 (48.035 vào, 3.402 ra), ~514 token/câu |

Lỗi còn lại: 2 câu ngoài phạm vi bị trả lời nhầm (M7-T32, M7-T94); 18 câu trong phạm vi bị từ chối do ngưỡng truy hồi 0,50 / lớp 2 quá chặt trên JD rất ngắn (T01, T08, T11, T12, T23, T24, T48, T50, T52, T56, T57, T59, T61, T64, T69, T70, T71, T72). Hướng xử lý: hạ ngưỡng truy hồi hoặc mở rộng ngữ cảnh đoạn cho JD ngắn, rồi chạy lại bộ 100 câu.

## 5. Ghi chú
- Kịch bản quay nằm trong `demos/`. Video, storyboard và DB quay thử được tách khỏi cây mã nguồn của nhánh bàn giao hội thoại, lưu trong gói minh chứng riêng. Dùng dữ liệu thử riêng khi quay, không chép đè DB đang dùng.
- Khi hợp nhất với `main`, giữ nền RAG v1/v2, LoRA reranker và M9 của nhóm; bổ sung lên trên: prompt `.md`, `guard.py`, `tokens.py` (đếm token qua `call_ollama`) và `signal_points` của M9.
- `app/run.py` dùng bản của `main` (có `--lora-adapter`, `--reranker-base`; bỏ `--m9-threshold`).
