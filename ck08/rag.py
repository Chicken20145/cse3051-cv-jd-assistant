"""Luồng hỏi đáp tài liệu thực tập CK08."""

import argparse
import json
import math
import re
from pathlib import Path
from time import perf_counter

from .guard import guard_question
from .prompt_loader import load_prompt
from .recommend import EMBED_MODEL, embedding_vectors
from .scoring import MODEL, call_ollama


SECTION_HEADER = re.compile(r"^##[ \t]+\[([a-z0-9-]+)\][ \t]+([^\n]+)$", re.MULTILINE)
STABLE_ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]*")
DEMO_QUESTIONS = (
    ("TC-05", "Hồ sơ thực tập phải nộp ở định dạng nào?"),
    ("TC-06", "Hạn cuối nộp hồ sơ thực tập là ngày nào?"),
)
PROMPT = load_prompt("rag_select")
ALLOWED_RAG_KINDS = ("jd", "source")
RAG_V2_GEN_PROMPT = load_prompt("rag_v2_generate")
RAG_V2_VERIFY_PROMPT = load_prompt("rag_v2_verify")

_INTERNAL_VAR_BRACKETED = re.compile(
    r"\s*[\(\[]\s*(?:[^)\]]*?\b)?(?:evidence_ids?|document_title|chunk_id)\b[^)\]]*[\)\]]",
    re.IGNORECASE,
)
_INTERNAL_EVIDENCE_INLINE = re.compile(
    r"\b(?:nguồn\s+)?evidence_ids?(?:\s*[:=]?\s*\[?[0-9,\s]+\]?)?",
    re.IGNORECASE,
)
_INTERNAL_CHUNK_INLINE = re.compile(r"\bchunk_id(?:\s*[:=]?\s*\S+)?", re.IGNORECASE)
_INTERNAL_TITLE_INLINE = re.compile(r"\bdocument_title\s*[:=]?\s*", re.IGNORECASE)
_ADMITS_MISSING_RE = re.compile(r"tài liệu(?: này)? không (?:đề cập|nêu|có thông tin)", re.IGNORECASE)


def clean_answer_text(text: str) -> str:
    """Remove accidentally leaked internal schema identifiers from generated answers."""
    if not isinstance(text, str):
        return ""
    cleaned = _INTERNAL_VAR_BRACKETED.sub("", text)
    cleaned = _INTERNAL_EVIDENCE_INLINE.sub("", cleaned)
    cleaned = _INTERNAL_CHUNK_INLINE.sub("", cleaned)
    cleaned = _INTERNAL_TITLE_INLINE.sub("", cleaned)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    cleaned = re.sub(r"\s+([,.;:?!])", r"\1", cleaned)
    return cleaned.strip()


def split_markdown(source, document_id, version):
    # shortcut: one chunk per annotated heading; add paragraph splitting when importing longer documents.
    if not all(isinstance(value, str) and STABLE_ID.fullmatch(value) for value in (document_id, version)):
        raise ValueError("Document ID and version must be stable identifiers")
    source = source.replace("\r\n", "\n")
    headings = list(SECTION_HEADER.finditer(source))
    if not headings and source.strip():
        raise ValueError("Mark each source section with ## [section-id] Title")
    chunks = []
    seen = set()
    for index, heading in enumerate(headings):
        section_id, title = heading.groups()
        end = headings[index + 1].start() if index + 1 < len(headings) else len(source)
        text = source[heading.end():end].strip()
        if section_id in seen or not title.strip() or not text:
            raise ValueError(f"Duplicate or empty section: {section_id}")
        if len(text.encode("utf-8")) > 1200:
            raise ValueError(f"Section too long for this prototype: {section_id}")
        chunks.append({
            "chunk_id": f"{document_id}@{version}/{section_id}",
            "document_id": document_id, "version": version,
            "section_id": section_id, "section": title.strip(), "text": text,
        })
        seen.add(section_id)
    return chunks


def evidence_spans(chunks):
    """Build short verbatim spans, retaining their source chunk."""
    spans = []
    for chunk in chunks:
        for piece in re.split(r"(?<=[.!?;])\s+|\n+", chunk["text"]):
            piece = piece.strip()
            while len(piece) > 300:
                cut = piece.rfind(" ", 0, 301)
                cut = 300 if cut < 3 else cut
                spans.append((chunk, piece[:cut]))
                piece = piece[cut:].strip()
            if len(piece) >= 3:
                spans.append((chunk, piece))
    return spans


def answer_from_sources(question, top_chunks, result):
    if guard_question(question)["blocked"]:
        return {**result, "status": "insufficient_evidence", "reason": "unsafe_prompt"}
    spans = evidence_spans(top_chunks)
    if not spans:
        return {**result, "status": "insufficient_evidence", "reason": "insufficient_source"}
    payload = {
        "model": MODEL, "stream": False, "think": False, "keep_alive": "2m",
        "options": {"num_ctx": 4096, "num_predict": 64, "temperature": 0, "seed": 42},
        "format": {
            "type": "object",
            "properties": {"evidence_id": {"enum": [None, *range(1, len(spans) + 1)]}},
            "required": ["evidence_id"], "additionalProperties": False,
        },
        "messages": [
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": json.dumps({
                "question": question,
                "sources": [{"evidence_id": i, "section": chunk["section"], "excerpt": excerpt}
                            for i, (chunk, excerpt) in enumerate(spans, 1)],
            }, ensure_ascii=False)},
        ],
    }
    try:
        response = call_ollama(payload)
        if response["done_reason"] != "stop":
            raise ValueError("Incomplete RAG output")
        output = json.loads(response["message"]["content"])
        if not isinstance(output, dict) or output.keys() != {"evidence_id"}:
            raise ValueError("Unexpected RAG result fields")
        evidence_id = output["evidence_id"]
    except (OSError, KeyError, TypeError, ValueError):
        return {**result, "status": "degraded", "reason": "generation_unavailable"}
    if evidence_id is None:
        return {**result, "status": "insufficient_evidence", "reason": "insufficient_source"}
    if type(evidence_id) is not int or not 1 <= evidence_id <= len(spans):
        return {**result, "status": "insufficient_evidence", "reason": "unverified_citation"}
    source, excerpt = spans[evidence_id - 1]
    citation = {**{key: value for key, value in source.items() if key != "text"}, "excerpt": excerpt}
    return {**result, "status": "answered", "reason": "grounded", "answer": excerpt, "citations": [citation]}


def ask(question, chunks, threshold):
    return ask_many([question], chunks, threshold)[0]


def filter_authorized_chunks(chunks):
    """Retain only authorized non-CV retrieval chunks (kind in ('jd', 'source') or unspecified)."""
    return [
        chunk for chunk in chunks
        if chunk.get("kind") is None or chunk.get("kind") in ALLOWED_RAG_KINDS
    ]


def verify_grounded_answer(question, cited_sources, answer, *, model=MODEL):
    """Run an independent second-pass verifier against cited chunk texts."""
    response = call_ollama({
        "model": model, "stream": False, "think": False, "keep_alive": "2m",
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
            {"role": "user", "content": json.dumps({
                "question": question, "cited_sources": cited_sources, "answer": answer,
            }, ensure_ascii=False)},
        ],
    })
    if response["done_reason"] != "stop":
        raise ValueError("Incomplete verification response")
    verdict = json.loads(response["message"]["content"])
    if (not isinstance(verdict, dict) or verdict.keys() != {"supported", "missing_info"}
            or type(verdict["supported"]) is not bool or type(verdict["missing_info"]) is not bool):
        raise ValueError("Unexpected verification fields")
    return verdict["supported"] and not verdict["missing_info"]


def answer_multi_source(question, top_chunks, result):
    """Answer from one or more chunk-level sources and verify strict grounding."""
    if not top_chunks:
        return {**result, "status": "insufficient_evidence", "reason": "insufficient_source"}
    sources = [
        {"evidence_id": i, "document_title": chunk["section"], "text": chunk["text"]}
        for i, chunk in enumerate(top_chunks, 1)
    ]
    try:
        response = call_ollama({
            "model": result["answer_model"], "stream": False, "think": False, "keep_alive": "2m",
            "options": {"num_ctx": 4096, "num_predict": 256, "temperature": 0, "seed": 42},
            "format": {
                "type": "object",
                "properties": {
                    "answerable": {"type": "boolean"},
                    "evidence_ids": {"type": "array", "items": {"type": "integer", "minimum": 1, "maximum": len(top_chunks)}},
                    "answer": {"type": ["string", "null"]},
                },
                "required": ["answerable", "evidence_ids", "answer"], "additionalProperties": False,
            },
            "messages": [
                {"role": "system", "content": RAG_V2_GEN_PROMPT},
                {"role": "user", "content": json.dumps({"question": question, "sources": sources}, ensure_ascii=False)},
            ],
        })
        if response["done_reason"] != "stop":
            raise ValueError("Incomplete RAG v2 output")
        output = json.loads(response["message"]["content"])
        if (not isinstance(output, dict) or output.keys() != {"answerable", "evidence_ids", "answer"}
                or type(output["answerable"]) is not bool or not isinstance(output["evidence_ids"], list)):
            raise ValueError("Unexpected RAG v2 result fields")
    except (OSError, KeyError, TypeError, ValueError):
        return {**result, "status": "degraded", "reason": "generation_unavailable"}

    raw_ids = output["evidence_ids"]
    if any(type(eid) is not int or not 1 <= eid <= len(top_chunks) for eid in raw_ids):
        return {**result, "status": "insufficient_evidence", "reason": "unverified_citation"}

    answer = clean_answer_text(output["answer"]) if isinstance(output["answer"], str) else ""
    if not output["answerable"] or not raw_ids or not answer:
        return {**result, "status": "insufficient_evidence", "reason": "insufficient_source"}

    citations, cited_for_verify, seen = [], [], set()
    for eid in raw_ids:
        if eid in seen:
            continue
        seen.add(eid)
        chunk = top_chunks[eid - 1]
        cited_for_verify.append({"document_title": chunk["section"], "text": chunk["text"]})
        citations.append({**{k: v for k, v in chunk.items() if k != "text"}, "excerpt": chunk["text"]})

    answer_lower = answer.lower()
    for idx, chunk in enumerate(top_chunks, 1):
        title = (chunk.get("section") or "").strip()
        if idx not in seen and len(title) >= 4 and title.lower() in answer_lower:
            seen.add(idx)
            cited_for_verify.append({"document_title": chunk["section"], "text": chunk["text"]})
            citations.append({**{k: v for k, v in chunk.items() if k != "text"}, "excerpt": chunk["text"]})

    if len(citations) == 1 and _ADMITS_MISSING_RE.search(answer):
        return {**result, "status": "insufficient_evidence", "reason": "answer_admits_missing_info"}

    try:
        verified = verify_grounded_answer(question, cited_for_verify, answer, model=result["answer_model"])
    except (OSError, KeyError, TypeError, ValueError):
        return {**result, "status": "degraded", "reason": "verification_unavailable"}
    if not verified:
        return {**result, "status": "insufficient_evidence", "reason": "unverified_or_missing_info"}
    return {**result, "status": "answered", "reason": "grounded", "answer": answer, "citations": citations}


def _run_rag_batch(questions, chunks, threshold, answer_fn, *, model=MODEL, top_k=3):
    questions = list(questions)
    if any(not isinstance(q, str) or not q.strip() or len(q.encode("utf-8")) > 1000 for q in questions):
        raise ValueError("Provide a question of at most 1000 UTF-8 bytes")
    if type(threshold) not in (int, float) or not -1 <= threshold <= 1:
        raise ValueError("Provide a cosine threshold between -1 and 1")
    if not questions:
        return []
    if len({c["chunk_id"] for c in chunks}) != len(chunks):
        raise ValueError("Duplicate chunk IDs in RAG corpus")

    def empty_result():
        return {
            "threshold": threshold, "score": None, "answer": None, "citations": [],
            "retrieved": [], "embedding_model": EMBED_MODEL, "answer_model": model,
        }

    if not chunks:
        return [{**empty_result(), "status": "insufficient_evidence", "reason": "no_retrieval"}
                for _ in questions]
    try:
        vectors, _ = embedding_vectors([*questions, *(c["section"] + chr(10) + c["text"] for c in chunks)])
    except (OSError, KeyError, TypeError, ValueError, OverflowError):
        return [{**empty_result(), "status": "degraded", "reason": "embedding_unavailable"}
                for _ in questions]
    corpus_vectors = vectors[len(questions):]
    results = []
    for question, query in zip(questions, vectors[:len(questions)], strict=True):
        ranked = []
        for chunk, vector in zip(chunks, corpus_vectors, strict=True):
            similarity = math.fsum(a * b for a, b in zip(query, vector, strict=True))
            ranked.append((max(-1.0, min(1.0, similarity)), chunk))
        ranked_sorted = sorted(ranked, key=lambda item: (-item[0], item[1]["chunk_id"]))
        top_report = ranked_sorted[:3]
        top_synth = ranked_sorted[:top_k]
        result = empty_result()
        result["retrieved"] = [
            {**{key: value for key, value in chunk.items() if key != "text"}, "score": score}
            for score, chunk in top_report
        ]
        result["score"] = top_report[0][0]
        if result["score"] < threshold:
            results.append({**result, "status": "insufficient_evidence", "reason": "below_threshold"})
        else:
            results.append(answer_fn(question, [chunk for _, chunk in top_synth], result))
    return results


def ask_many(questions, chunks, threshold):
    """Evaluate questions sharing one authorized corpus in a single embedding batch."""
    return _run_rag_batch(questions, chunks, threshold, answer_from_sources)


def ask_many_v2(questions, chunks, threshold, *, model=MODEL, top_k=5):
    """Evaluate questions using multi-source chunk citations, strict verifier, and CV-exclusion guard."""
    return _run_rag_batch(
        questions, filter_authorized_chunks(chunks), threshold, answer_multi_source, model=model, top_k=top_k
    )


def ask_v2(question, chunks, threshold, *, model=MODEL, top_k=5):
    """Answer one question using the upgraded multi-source verified RAG pipeline."""
    return ask_many_v2([question], chunks, threshold, model=model, top_k=top_k)[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--threshold", required=True, type=float, help="Ngưỡng cosine t.")
    parser.add_argument("--question", help="Bỏ trống để chạy hai ca mẫu TC-05 và TC-06.")
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1] / "samples" / "sample_regulations.md")
    parser.add_argument("--document-id", default="quy-che-thuc-tap")
    parser.add_argument("--version", default="1")
    args = parser.parse_args()
    chunks = split_markdown(args.source.read_text(encoding="utf-8"), args.document_id, args.version)
    if args.question is not None:
        result = ask(args.question, chunks, args.threshold)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return int(result["status"] == "degraded")
    cases = []
    for case_id, question in DEMO_QUESTIONS:
        start = perf_counter()
        result = ask(question, chunks, args.threshold)
        cases.append({
            "case": case_id, "question": question, "wall_s": round(perf_counter() - start, 3), "result": result,
        })
    print(json.dumps({"threshold": args.threshold, "chunks": chunks, "cases": cases}, ensure_ascii=False, indent=2))
    positive, negative = (case["result"] for case in cases)
    return int(not (
        positive["status"] == "answered" and "PDF" in positive["answer"]
        and positive["citations"][0]["section_id"] == "ho-so"
        and negative["status"] == "insufficient_evidence" and negative["reason"] == "insufficient_source"
        and negative["score"] >= args.threshold
    ))


if __name__ == "__main__":
    raise SystemExit(main())
