"""Translate local CK08 model results to the existing API contracts."""
from itertools import islice
import re

from app.security import fail
from ck08.rag import ask
from ck08.scoring import PairTooLarge, SCORES, score_pair


RUBRIC = [
    {"id": "skills", "description": "CV nêu các kỹ năng chuyên môn mà JD yêu cầu; chỉ đạt một phần nếu mới nêu một số kỹ năng."},
    {"id": "practice", "description": "CV có dự án hoặc kinh nghiệm mô tả đã thực hiện công việc nêu trong JD."},
    {"id": "requirements", "description": "CV có minh chứng đáp ứng điều kiện cụ thể khác nêu trong JD, như thời gian thực tập."},
]
EXPLANATIONS = {
    "met": "Hồ sơ có thông tin đáp ứng tiêu chí này.",
    "partial": "Thông tin trong hồ sơ đáp ứng một phần tiêu chí này.",
    "insufficient_evidence": "Hồ sơ chưa có thông tin đủ để đối chiếu tiêu chí này.",
}


def evaluate(cv, jd):
    try:
        result = score_pair(cv["text"], jd["text"], RUBRIC)
    except PairTooLarge:
        fail(422, "AI_INPUT_TOO_LONG", "CV và tin tuyển dụng quá dài để đối chiếu. Hãy dùng bản tóm tắt.")
    if result["status"] != "ok":
        if result["error"] == "provider_unavailable":
            raise OSError("Local evaluation unavailable")
        raise ValueError("Invalid local evaluation output")
    rows = result["results"]
    return {
        "score": round(100 * sum(SCORES[row["verdict"]] or 0 for row in rows) / len(RUBRIC), 2),
        "criteria": [{"criterion": criterion["description"], "label": row["verdict"],
                      "cv_evidence": row["evidence"] or "", "explanation": EXPLANATIONS[row["verdict"]]}
                     for criterion, row in zip(RUBRIC, rows, strict=True)],
        "suggestions": [], "model_id": result["model"], "rubric_version": "ck08-web-demo-v1", "mode": "local",
    }


def answer(question, sources):
    if len(question.encode("utf-8")) > 1000:
        fail(422, "AI_INPUT_TOO_LONG", "Câu hỏi quá dài. Hãy rút gọn rồi thử lại.")
    chunks = []
    for source in sources:
        # shortcut: cap each source at 16 excerpts in the demo; replace with a section registry for full documents.
        spans = re.finditer(r".{1,360}(?=\s|$)|.{1,360}", source["text"])
        for index, span in enumerate(islice((part for part in spans if part.group().strip()), 16)):
            chunks.append({"chunk_id": f"{source['id']}@{source['version']}/{index}",
                           "document_id": source["id"], "version": source["version"],
                           "section": source["title"], "text": span.group().strip()})
    result = ask(question, chunks, 0.40)
    if result["status"] == "degraded":
        raise OSError("Local document answer unavailable")
    citations = [{"document_id": c["document_id"], "version": c["version"],
                  "section": "document", "quote": c["excerpt"]} for c in result["citations"]]
    return {"answer": citations[0]["quote"] if citations else "Chưa đủ tài liệu để trả lời câu hỏi này.",
            "abstained": not citations, "citations": citations,
            "model_id": result["answer_model"], "mode": "local"}
