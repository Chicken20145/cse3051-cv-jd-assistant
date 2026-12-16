# Thư mục Prompt Hệ thống (CK08)

Toàn bộ prompt và chỉ dẫn hệ thống được tách khỏi mã nguồn Python, quản lý tập trung tại đây và nạp qua `ck08/prompt_loader.py`.

## Danh mục
- `rag_select.md` — Chọn trích đoạn trả lời trực tiếp (`ck08.rag.PROMPT`)
- `rag_v2_generate.md` — Sinh câu trả lời hỏi đáp quy chế dựa strictly trên nguồn (`ck08.rag.RAG_V2_GEN_PROMPT`)
- `rag_v2_verify.md` — Lớp 2 kiểm chứng từng ý câu trả lời so với nguồn trích dẫn (`ck08.rag.RAG_V2_VERIFY_PROMPT`)
- `recommend_explain.md` — Trích bằng chứng nguyên văn giải thích gợi ý Top-5 (`ck08.recommend.EXPLANATION_PROMPT`)
- `recommend_check.md` — Kiểm chứng cặp trích dẫn CV–JD (`ck08.recommend.EXPLANATION_CHECK_PROMPT`)
- `scoring_rubric.md` — Chấm bằng chứng CV theo rubric (`ck08.scoring.SYSTEM`)
- `eval_portal.md` — Đánh giá CV–JD trên cổng web (`app.local_ai.EVAL_PROMPT`)
- `rag_v1_select.md` - Ch?n do?n tr�ch h?i d�p b?n v1 (`app.local_ai.RAG_PROMPT`)
