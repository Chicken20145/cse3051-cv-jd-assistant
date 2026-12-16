"""Local Ollama adapter for /api/v1/answers (RAG) and /api/v1/evaluations."""
import json
import math
import re

from app.cv_portal import valid_excerpt
from ck08.recommend import embedding_vectors
from ck08.scoring import call_ollama
from ck08 import rag
from ck08.guard import SAFE_REFUSAL_MESSAGE, guard_question, is_safe_output
from ck08.prompt_loader import load_prompt
from ck08.tokens import track_usage

RAG_PROMPT = load_prompt("rag_v1_select")
EVAL_PROMPT = load_prompt("eval_portal")
EVAL_SCHEMA = {
    "type": "object",
    "properties": {
        "criteria": {
            "type": "array",
            "minItems": 1,
            "maxItems": 3,
            "items": {
                "type": "object",
                "properties": {
                    "criterion": {"type": "string"},
                    "label": {"type": "string", "enum": ["met", "partial", "insufficient_evidence"]},
                    "cv_evidence": {"type": "string"},
                    "explanation": {"type": "string"},
                },
                "required": ["criterion", "label", "cv_evidence", "explanation"],
                "additionalProperties": False,
            },
        },
        "suggestions": {"type": "array", "items": {"type": "string"}, "maxItems": 5},
    },
    "required": ["criteria", "suggestions"],
    "additionalProperties": False,
}


def _verbatim_spans(sources):
    spans = []
    for src in sources:
        text = src.get("text") or ""
        for piece in re.split(r"(?<=[.!?;])\s+|\n+", text):
            piece = piece.strip()
            while len(piece) > 300:
                cut = piece.rfind(" ", 0, 301)
                cut = 300 if cut < 3 else cut
                chunk = piece[:cut].strip()
                if len(chunk) >= 3 and chunk in text:
                    spans.append((src, chunk))
                piece = piece[cut:].strip()
            if len(piece) >= 3 and piece in text:
                spans.append((src, piece))
    return spans


def _filter_authorized_sources(sources):
    """Drop CV and invalid-kind documents at the shared adapter layer (both v1 and v2)."""
    return [
        src for src in (sources or [])
        if isinstance(src, dict) and (src.get("kind") is None or src.get("kind") in ("jd", "source"))
    ]


class LocalOllamaAI:
    def __init__(self, chat_model="qwen2.5:3b", rag_threshold=0.50, rag_version="v1"):
        if rag_version not in ("v1", "v2"):
            raise ValueError("Unknown RAG version")
        self.chat_model = chat_model
        self.rag_threshold = rag_threshold
        self.rag_version = rag_version
        self.last_retrieved = []

    def _abstain(self, message="Chưa tìm thấy thông tin đủ căn cứ trong tài liệu hiện có."):
        return {
            "answer": message, "abstained": True, "citations": [],
            "model_id": self.chat_model, "mode": "local",
        }

    def answer(self, question, sources):
        self.last_retrieved = []
        with track_usage() as usage:
            if isinstance(question, str) and guard_question(question)["blocked"]:
                out = self._abstain(SAFE_REFUSAL_MESSAGE)
            else:
                out = self._answer_core(question, sources)
                if not out.get("abstained") and not is_safe_output(out.get("answer")):
                    out = self._abstain()
        return {**out, "token_usage": usage.summary()}

    def _answer_core(self, question, sources):
        sources = _filter_authorized_sources(sources)
        if self.rag_version == "v2":
            return self._answer_v2(question, sources)
        if not sources:
            return self._abstain("Hiện chưa có tài liệu quy chế hoặc JD nguồn để trả lời câu hỏi này.")
        spans = _verbatim_spans(sources)
        if not spans:
            return self._abstain()
        vectors, _ = embedding_vectors([question, *(s for _, s in spans)])
        q_vec = vectors[0]
        ranked = sorted(
            ((math.fsum(a * b for a, b in zip(q_vec, v, strict=True)), idx)
             for idx, v in enumerate(vectors[1:])),
            key=lambda item: -item[0],
        )[:8]
        self.last_retrieved = [
            {
                "chunk_id": f"{spans[idx][0]['id']}@{spans[idx][0]['version']}/{idx}",
                "document_id": spans[idx][0]["id"],
                "version": spans[idx][0]["version"],
                "section": spans[idx][0].get("title", ""),
                "score": round(score, 6),
            }
            for score, idx in ranked[:3]
        ]
        if not ranked or ranked[0][0] < self.rag_threshold:
            return self._abstain()
        top_spans = [spans[idx] for _, idx in ranked]
        payload = {
            "model": self.chat_model, "stream": False, "think": False, "keep_alive": "2m",
            "options": {"num_ctx": 4096, "num_predict": 64, "temperature": 0, "seed": 42},
            "format": {
                "type": "object",
                "properties": {"evidence_id": {"enum": [None, *range(1, len(top_spans) + 1)]}},
                "required": ["evidence_id"], "additionalProperties": False,
            },
            "messages": [
                {"role": "system", "content": RAG_PROMPT},
                {"role": "user", "content": json.dumps({
                    "question": question,
                    "sources": [{"evidence_id": i, "title": src["title"], "excerpt": span}
                                for i, (src, span) in enumerate(top_spans, 1)],
                }, ensure_ascii=False)},
            ],
        }
        res = call_ollama(payload)
        if res.get("done_reason") != "stop":
            raise ValueError("Incomplete RAG output")
        out = json.loads(res["message"]["content"])
        ev_id = out.get("evidence_id")
        if type(ev_id) is not int or not 1 <= ev_id <= len(top_spans):
            return self._abstain()
        src, span = top_spans[ev_id - 1]
        if span not in src["text"]:
            return self._abstain()
        return {
            "answer": span, "abstained": False,
            "citations": [{"document_id": src["id"], "version": src["version"], "section": "document", "quote": span}],
            "model_id": self.chat_model, "mode": "local",
        }

    def _answer_v2(self, question, sources):
        if len(question.encode("utf-8")) > 1000:
            from app.security import fail
            fail(422, "AI_INPUT_TOO_LONG", "Câu hỏi quá dài. Hãy rút gọn rồi thử lại.")
        chunks = []
        for source in sources:
            if source.get("kind") not in ("jd", "source"):
                continue
            # Retain exact source text; the API verifies the original document/version again.
            pieces = []
            for paragraph in re.split(r"\n[ \t]*\n|(?m:^#{1,6}[ \t]+)", source["text"]):
                paragraph = paragraph.strip()
                while len(paragraph) > 600:
                    cut = max(paragraph.rfind(mark, 0, 600) + len(mark) for mark in (". ", "; ", "\n"))
                    if cut < 2:
                        cut = paragraph.rfind(" ", 0, 600)
                    if cut < 1:
                        cut = 600
                    pieces.append(paragraph[:cut].strip())
                    paragraph = paragraph[cut:].strip()
                if paragraph:
                    pieces.append(paragraph)
            for index, text in enumerate(pieces):
                if text:
                    chunks.append({"chunk_id": f"{source['id']}@{source['version']}/{index}",
                                   "document_id": source["id"], "version": source["version"],
                                   "section": source["title"], "kind": source["kind"], "text": text})
        if not chunks:
            return self._abstain()
        result = rag.ask_v2(question, chunks, self.rag_threshold, model=self.chat_model)
        self.last_retrieved = list(result.get("retrieved") or [])[:3]
        if result["status"] == "degraded":
            raise OSError("Local document answer unavailable")
        if result["status"] != "answered":
            return self._abstain()
        registry = {c["chunk_id"]: c for c in chunks}
        citations = []
        for c in result.get("citations", []):
            original = registry.get(c.get("chunk_id"))
            quote = c.get("excerpt")
            if (original is None or not isinstance(quote, str) or not quote.strip()
                    or quote not in original["text"]
                    or any(type(c.get(k)) is not int for k in ("document_id", "version"))
                    or any(c.get(k) != original[k] for k in ("document_id", "version"))):
                return self._abstain()
            citations.append({"document_id": original["document_id"], "version": original["version"],
                              "section": "document", "quote": quote})
        if not citations or not isinstance(result.get("answer"), str) or not result["answer"].strip():
            return self._abstain()
        return {"answer": result["answer"], "abstained": False, "citations": citations,
                "model_id": self.chat_model, "mode": "local"}

    def evaluate(self, cv, jd):
        with track_usage() as usage:
            out = self._evaluate_core(cv, jd)
        return {**out, "token_usage": usage.summary()}

    def _evaluate_core(self, cv, jd):
        payload = {
            "model": self.chat_model, "stream": False, "think": False, "keep_alive": "2m",
            "options": {"num_ctx": 6144, "num_predict": 512, "temperature": 0, "seed": 42},
            "format": EVAL_SCHEMA,
            "messages": [
                {"role": "system", "content": EVAL_PROMPT},
                {"role": "user", "content": json.dumps({
                    "cv_text": cv["text"][:4000], "jd_title": jd["title"], "jd_text": jd["text"][:2000],
                }, ensure_ascii=False)},
            ],
        }
        res = call_ollama(payload)
        if res.get("done_reason") != "stop":
            raise ValueError("Incomplete evaluation output")
        data = json.loads(res["message"]["content"])
        criteria, points = [], {"met": 100.0, "partial": 50.0, "insufficient_evidence": 0.0}
        for item in (data.get("criteria") or [])[:3]:
            crit = (item.get("criterion") or "Tiêu chí chuyên môn").strip()[:200] or "Tiêu chí chuyên môn"
            label = item.get("label") if item.get("label") in points else "insufficient_evidence"
            ev = ""
            if label != "insufficient_evidence":
                verified = valid_excerpt(item.get("cv_evidence", ""), cv["text"])
                if verified:
                    ev = verified
                else:
                    label = "insufficient_evidence"
            expl = (item.get("explanation") or "Đối chiếu theo nội dung CV và JD.").strip()[:2000] or "Đối chiếu theo nội dung CV và JD."
            criteria.append({"criterion": crit, "label": label, "cv_evidence": ev, "explanation": expl})
        if not criteria:
            criteria.append({
                "criterion": "Đối chiếu tổng quan", "label": "insufficient_evidence",
                "cv_evidence": "", "explanation": "Chưa đủ căn cứ nguyên văn để chấm tự động.",
            })
        score = round(sum(points[c["label"]] for c in criteria) / len(criteria), 1)
        suggestions = [s.strip()[:200] for s in (data.get("suggestions") or []) if isinstance(s, str) and s.strip()][:5]
        return {
            "score": score, "criteria": criteria, "suggestions": suggestions,
            "model_id": self.chat_model, "rubric_version": "v1", "mode": "local",
        }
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
