# Bàn giao giao diện hội thoại Hỏi đáp & đo token (Phần A → B)

Cập nhật trên nền PR #3 (`2c2fd40`). B giữ nguyên RAG, mô hình xếp hạng, ngưỡng và các kiểm tra bảo mật hiện có.

## 1. Hợp đồng JSON `token_usage` tương thích

Request `POST /api/v1/answers` giữ nguyên `{"question": "..."}` (mỗi câu hỏi được xử lý độc lập, không gửi lịch sử hội thoại lên mô hình).

Response `AnswerOut` (và `EvaluationResult`) giữ `token_usage` tùy chọn với 3 giá trị `source`:

```json
{
  "answer": "Thời gian thực tập tối thiểu là 8 tuần.",
  "abstained": false,
  "citations": [
    {"document_id": 7, "version": 1, "section": "document", "quote": "Thời gian thực tập tối thiểu 8 tuần."}
  ],
  "model_id": "qwen2.5:3b",
  "mode": "local",
  "token_usage": {
    "prompt_tokens": 240,
    "completion_tokens": 52,
    "total_tokens": 292,
    "source": "ollama"
  }
}
```

- `source: "ollama"`: mọi lệnh `call_ollama` trong lượt đều có `prompt_eval_count` và `eval_count` là số nguyên không âm (không nhận `bool`); RAG v2 hai lượt (sinh + kiểm chứng) tự cộng tổng đúng một lần qua `track_usage()` cô lập theo ngữ cảnh. Chỉ đếm token mô hình chat, không đếm token embedding.
- `source: "estimated"`: có ít nhất một lệnh `call_ollama` thiếu hoặc sai định dạng metadata token; tổng kết hợp phần đo được và phần ước tính. UI gắn nhãn **Ước tính**.
- `source: "none"`: chưa gọi LLM (ví dụ bị chặn sớm bởi bộ lọc prompt, không có nguồn hoặc dưới ngưỡng truy hồi); trả `0 / 0 / 0` thay vì ước tính giả. UI gắn nhãn **Chưa gọi AI**.
- Nếu thiếu hoàn toàn `token_usage`, UI hiển thị `Chưa có dữ liệu token` (không hiển thị `0` thực tế).

## 2. Phạm vi và giới hạn giao diện Hỏi đáp

- Lưu hội thoại chỉ trong RAM của trang (không ghi `localStorage`, `sessionStorage` hay SQLite).
- Giữ lượt hỏi đáp khi chuyển tab trong cùng phiên; xóa ngay khi bấm **Xóa hội thoại**, đăng xuất, đăng nhập/đổi tài khoản hoặc đổi mật khẩu; phản hồi/lỗi đến muộn sau xóa hoặc đổi phiên bị bỏ qua.
- Nút **Sao chép hội thoại** xuất bản thuần văn bản (câu hỏi, câu trả lời, trích dẫn, token từng lượt và tổng phiên tách thực tế/ước tính).
- Mọi nội dung không tin cậy (`question`, `answer`, `quote`) chỉ gán bằng `textContent`, không dùng `innerHTML`.

## 3. Lệnh kiểm thử tập trung

```powershell
python -m pytest -q tests/test_prompt_files.py tests/test_prompt_guard.py tests/test_token_counter.py tests/test_token_usage_api.py tests/test_role_b_integration.py tests/test_local_ai.py
node --test tests/test_chat_ui.js tests/test_chat_ui_session.js
node --check app/static/portal.js
node --check app/static/qa-tokens.js
node --check app/static/qa-chat.js
```

## 4. Hạng mục còn mở (chưa đánh dấu hoàn tất)

- Kiểm chứng end-to-end bộ 100 câu hỏi trên Ollama thật (chưa chạy; không tuyên bố 100/100).
- Cổng hợp nhất vào `main` của PR #3 (giới hạn `<200` dòng/PR và rà tệp nhị phân) đang chờ Codex xử lý Git; nhánh này chưa được hợp nhất vào `main`.

## 5. Nhận bản cập nhật

Nhánh bàn giao là `feat/ck08-chat-token-handoff`, đã chứa toàn bộ mã của PR #3 và bản sửa hội thoại. Chuyển nhánh khi thư mục làm việc đã lưu các thay đổi riêng.

```powershell
git fetch origin
git switch --track origin/feat/ck08-chat-token-handoff
python -m pytest -q
node --test tests/test_chat_ui.js tests/test_chat_ui_session.js
```

Nếu đã có nhánh này tại máy, dùng `git switch feat/ck08-chat-token-handoff` rồi `git pull --ff-only`. Dùng môi trường hiện có và `requirements-ai.lock`. Không chép đè cơ sở dữ liệu đang dùng. Lệnh chạy web và cấu hình Ollama của B giữ nguyên.

Codex đã kiểm tra 207 bài Python, 18 kiểm thử con và 8 ca JavaScript. Kiểm tra trình duyệt với nguồn thử và phản hồi có kiểm soát xác nhận giữ ba lượt, sao chép, tổng token, xóa khi đang chờ, đăng xuất/đổi tài khoản và không thực thi HTML nhập vào. Đây là kiểm tra hành vi web, chưa đo lại độ đúng của RAG.

Video, ảnh storyboard và DB quay thử của PR #3 được giữ trong gói minh chứng riêng, không nằm ở cây mã nguồn nhánh bàn giao. Kịch bản JSON vẫn được giữ. PR #3 chưa vào main. Không thay quy tắc CI dưới 200 dòng hoặc tự phê duyệt.
