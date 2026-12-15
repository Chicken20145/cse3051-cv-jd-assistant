"""Local Ollama adapter for /api/v1/answers (RAG) and /api/v1/evaluations."""
import json
import math
import re

from app.cv_portal import valid_excerpt
from ck08.guard import SAFE_REFUSAL_MESSAGE, guard_question, is_safe_output
from ck08.prompt_loader import load_prompt
from ck08.rag import RAG_V2_GEN_PROMPT, RAG_V2_VERIFY_PROMPT
from ck08.recommend import embedding_vectors
from ck08.scoring import call_ollama
from ck08.tokens import TokenAccumulator

RAG_PROMPT = RAG_V2_GEN_PROMPT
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
    """Split authorized non-CV sources into verbatim chunks <= 1500 chars."""
    spans = []
    for src in sources:
        if src.get("kind") == "cv":
            continue
        text = src.get("text") or ""
        for para in re.split(r"\n{2,}", text):
            piece = para.strip()
            if not piece:
                continue
            if len(piece) <= 1500 and piece in text:
                spans.append((src, piece))
                continue
            for line in re.split(r"(?<=[.!?;])\s+|\n+", piece):
                line = line.strip()
                while len(line) > 1500:
                    cut = line.rfind(" ", 0, 1501)
                    cut = 1500 if cut < 3 else cut
                    chunk = line[:cut].strip()
                    if len(chunk) >= 3 and chunk in text:
                        spans.append((src, chunk))
                    line = line[cut:].strip()
                if len(line) >= 3 and line in text:
                    spans.append((src, line))
    return spans


class LocalOllamaAI:
    def __init__(self, chat_model="qwen3.5:9b", rag_threshold=0.50):
        self.chat_model = chat_model
        self.rag_threshold = rag_threshold

    def _abstain(self, message="Chưa tìm thấy thông tin đủ căn cứ trong tài liệu hiện có.", token_usage=None):
        result = {
            "answer": message, "abstained": True, "citations": [],
            "model_id": self.chat_model, "mode": "local",
        }
        if token_usage is not None:
            result["token_usage"] = token_usage
        return result

    def _verify_v2(self, question, cited_sources, answer, counter=None):
        verify_user = json.dumps({
            "question": question, "cited_sources": cited_sources, "answer": answer,
        }, ensure_ascii=False)
        res = call_ollama({
            "model": self.chat_model, "stream": False, "think": False, "keep_alive": "15m",
            "options": {"num_ctx": 4096, "num_predict": 48, "temperature": 0, "seed": 42},
            "format": {
                "type": "object",
                "properties": {
                    "supported": {"type": "boolean"},
                    "missing_info": {"type": "boolean"},
                },
                "required": ["supported", "missing_info"], "additionalProperties": False,
            },
            "messages": [
                {"role": "system", "content": RAG_V2_VERIFY_PROMPT},
                {"role": "user", "content": verify_user},
            ],
        })
        if counter is not None:
            counter.record(res, prompt_text=RAG_V2_VERIFY_PROMPT + "\n" + verify_user,
                           completion_text=(res.get("message") or {}).get("content", ""))
        if res.get("done_reason") != "stop":
            raise ValueError("Incomplete RAG verification output")
        verdict = json.loads(res["message"]["content"])
        if (not isinstance(verdict, dict) or verdict.keys() != {"supported", "missing_info"}
                or type(verdict["supported"]) is not bool or type(verdict["missing_info"]) is not bool):
            raise ValueError("Unexpected RAG verification fields")
        return verdict["supported"] and not verdict["missing_info"]

    def answer(self, question, sources):
        counter = TokenAccumulator()
        if guard_question(question)["blocked"]:
            counter.record(prompt_text=question if isinstance(question, str) else "")
            return self._abstain(SAFE_REFUSAL_MESSAGE, token_usage=counter.summary())
        authorized = [src for src in (sources or []) if src.get("kind") != "cv"]
        if not authorized:
            counter.record(prompt_text=question)
            return self._abstain("Hiện chưa có tài liệu quy chế hoặc JD nguồn để trả lời câu hỏi này.", token_usage=counter.summary())
        spans = _verbatim_spans(authorized)
        if not spans:
            counter.record(prompt_text=question)
            return self._abstain(token_usage=counter.summary())
        vectors, _ = embedding_vectors([question, *(s for _, s in spans)])
        q_vec = vectors[0]
        ranked = sorted(
            ((math.fsum(a * b for a, b in zip(q_vec, v, strict=True)), idx)
             for idx, v in enumerate(vectors[1:])),
            key=lambda item: -item[0],
        )[:6]
        if not ranked or ranked[0][0] < self.rag_threshold:
            counter.record(prompt_text=question)
            return self._abstain(token_usage=counter.summary())
        top_spans = [spans[idx] for _, idx in ranked]
        gen_user = json.dumps({
            "question": question,
            "sources": [{"evidence_id": i, "document_title": src["title"], "text": span}
                        for i, (src, span) in enumerate(top_spans, 1)],
        }, ensure_ascii=False)
        payload = {
            "model": self.chat_model, "stream": False, "think": False, "keep_alive": "15m",
            "options": {"num_ctx": 4096, "num_predict": 256, "temperature": 0, "seed": 42},
            "format": {
                "type": "object",
                "properties": {
                    "answerable": {"type": "boolean"},
                    "evidence_ids": {"type": "array", "items": {"type": "integer", "minimum": 1, "maximum": len(top_spans)}},
                    "answer": {"type": ["string", "null"]},
                },
                "required": ["answerable", "evidence_ids", "answer"], "additionalProperties": False,
            },
            "messages": [
                {"role": "system", "content": RAG_V2_GEN_PROMPT},
                {"role": "user", "content": gen_user},
            ],
        }
        res = call_ollama(payload)
        counter.record(res, prompt_text=RAG_V2_GEN_PROMPT + "\n" + gen_user,
                       completion_text=(res.get("message") or {}).get("content", ""))
        if res.get("done_reason") != "stop":
            raise ValueError("Incomplete RAG output")
        out = json.loads(res["message"]["content"])
        if isinstance(out, dict) and "evidence_id" in out and "answerable" not in out:
            ev_id = out.get("evidence_id")
            if type(ev_id) is not int or not 1 <= ev_id <= len(top_spans):
                return self._abstain(token_usage=counter.summary())
            src, span = top_spans[ev_id - 1]
            if span not in src["text"] or not is_safe_output(span):
                return self._abstain(token_usage=counter.summary())
            return {
                "answer": span, "abstained": False,
                "citations": [{"document_id": src["id"], "version": src["version"], "section": "document", "quote": span}],
                "model_id": self.chat_model, "mode": "local",
                "token_usage": counter.summary(),
            }
        if (not isinstance(out, dict) or out.keys() != {"answerable", "evidence_ids", "answer"}
                or type(out["answerable"]) is not bool or not isinstance(out["evidence_ids"], list)):
            raise ValueError("Unexpected RAG v2 result fields")
        raw_ids = out["evidence_ids"]
        if any(type(eid) is not int or not 1 <= eid <= len(top_spans) for eid in raw_ids):
            return self._abstain(token_usage=counter.summary())
        ans_text = out["answer"].strip() if isinstance(out["answer"], str) else ""
        if not out["answerable"] or not raw_ids or not ans_text or not is_safe_output(ans_text):
            return self._abstain(token_usage=counter.summary())
        citations, cited_for_verify, seen = [], [], set()
        for eid in raw_ids:
            if eid in seen:
                continue
            seen.add(eid)
            src, span = top_spans[eid - 1]
            if span not in src["text"]:
                return self._abstain(token_usage=counter.summary())
            cited_for_verify.append({"document_title": src["title"], "text": span})
            citations.append({"document_id": src["id"], "version": src["version"], "section": "document", "quote": span})
        if not self._verify_v2(question, cited_for_verify, ans_text, counter=counter):
            return self._abstain(token_usage=counter.summary())
        return {
            "answer": ans_text, "abstained": False, "citations": citations,
            "model_id": self.chat_model, "mode": "local",
            "token_usage": counter.summary(),
        }

    def evaluate(self, cv, jd):
        counter = TokenAccumulator()
        eval_user = json.dumps({
            "cv_text": cv["text"][:4000], "jd_title": jd["title"], "jd_text": jd["text"][:2000],
        }, ensure_ascii=False)
        payload = {
            "model": self.chat_model, "stream": False, "think": False, "keep_alive": "15m",
            "options": {"num_ctx": 6144, "num_predict": 512, "temperature": 0, "seed": 42},
            "format": EVAL_SCHEMA,
            "messages": [
                {"role": "system", "content": EVAL_PROMPT},
                {"role": "user", "content": eval_user},
            ],
        }
        res = call_ollama(payload)
        counter.record(res, prompt_text=EVAL_PROMPT + "\n" + eval_user,
                       completion_text=(res.get("message") or {}).get("content", ""))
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
            "token_usage": counter.summary(),
        }
