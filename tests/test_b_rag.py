import json
import unittest
from pathlib import Path
from unittest.mock import patch

from ck08.rag import ask, ask_many_v2, ask_v2, evidence_spans, filter_authorized_chunks, split_markdown


SOURCE = (Path(__file__).resolve().parent / "fixtures/b/sample_regulations.md").read_text(encoding="utf-8")
VECTORS = [[1, 0], [1, 0], [0, 1], [0.6, 0.8], [-1, 0]]


def chat_response(evidence_id):
    return {"done_reason": "stop", "message": {"content": json.dumps({
        "evidence_id": evidence_id,
    })}}


class RagTest(unittest.TestCase):
    def test_long_source_spans_are_short_verbatim_substrings(self):
        original = "Hồ sơ PDF; " + ("thông tin " * 31) + "hết."
        chunks = split_markdown("## [pdf] Hồ sơ\n\n" + original, "rules", "1")
        spans = evidence_spans(chunks)
        self.assertGreater(len(spans), 1)
        self.assertEqual(spans[0][1], "Hồ sơ PDF;")
        self.assertTrue(all(3 <= len(excerpt) <= 300 and excerpt in original for _, excerpt in spans))

    def test_headings_keep_document_section_version_and_text(self):
        chunks = split_markdown(SOURCE, "quy-che-thuc-tap", "1")
        self.assertEqual(len(chunks), 4)
        self.assertEqual(chunks[0]["chunk_id"], "quy-che-thuc-tap@1/ho-so")
        self.assertEqual(chunks[0]["section"], "Hồ sơ ứng tuyển")
        self.assertEqual(chunks[0]["version"], "1")
        self.assertIn("PDF", chunks[0]["text"])
        self.assertNotIn("cổng thực tập", chunks[0]["text"])

    @patch("ck08.rag.call_ollama")
    @patch("ck08.rag.embedding_vectors")
    def test_returns_only_top_three_and_refuses_below_threshold(self, embed, chat):
        chunks = split_markdown(SOURCE, "quy-che-thuc-tap", "1")
        embed.return_value = ([[1, 0], [0.6, 0.8], [0, 1], [0.28, 0.96], [-1, 0]], 2)
        result = ask("Nộp hồ sơ định dạng gì?", chunks, 0.7)
        self.assertEqual(result["status"], "insufficient_evidence")
        self.assertEqual(result["reason"], "below_threshold")
        self.assertEqual(result["score"], 0.6)
        self.assertEqual([item["section_id"] for item in result["retrieved"]], ["ho-so", "phan-hoi", "lien-he"])
        self.assertEqual(result["citations"], [])
        chat.assert_not_called()

    @patch("ck08.rag.call_ollama")
    @patch("ck08.rag.embedding_vectors", return_value=(VECTORS, 2))
    def test_sufficient_evidence_answers_with_exact_citation(self, embed, chat):
        chunks = split_markdown(SOURCE, "quy-che-thuc-tap", "1")
        sentence = "Sinh viên nộp hồ sơ thực tập dưới dạng PDF."
        chat.return_value = chat_response(1)
        result = ask("Hồ sơ thực tập phải nộp ở định dạng nào?", chunks, 0.8)
        self.assertEqual(result["status"], "answered")
        self.assertEqual(result["answer"], sentence)
        self.assertEqual(result["citations"][0]["chunk_id"], chunks[0]["chunk_id"])
        self.assertEqual(result["citations"][0]["excerpt"], sentence)

    @patch("ck08.rag.call_ollama")
    @patch("ck08.rag.embedding_vectors", return_value=(VECTORS, 2))
    def test_relevant_but_insufficient_source_refuses_above_threshold(self, embed, chat):
        chunks = split_markdown(SOURCE, "quy-che-thuc-tap", "1")
        chat.return_value = chat_response(None)
        result = ask("Hạn cuối nộp hồ sơ thực tập là ngày nào?", chunks, 0.8)
        self.assertGreaterEqual(result["score"], result["threshold"])
        self.assertEqual(result["status"], "insufficient_evidence")
        self.assertEqual(result["reason"], "insufficient_source")
        self.assertIsNone(result["answer"])
        self.assertEqual(result["citations"], [])

    @patch("ck08.rag.call_ollama")
    @patch("ck08.rag.embedding_vectors", return_value=(VECTORS, 2))
    def test_out_of_range_or_non_integer_span_is_never_returned(self, embed, chat):
        chunks = split_markdown(SOURCE, "quy-che-thuc-tap", "1")
        for response in (
            chat_response(999),
            chat_response("1"),
            chat_response(True),
        ):
            with self.subTest(response=response):
                chat.return_value = response
                result = ask("Hạn nộp hồ sơ là khi nào?", chunks, 0.8)
                self.assertEqual(result["reason"], "unverified_citation")
                self.assertIsNone(result["answer"])
                self.assertEqual(result["citations"], [])

    @patch("ck08.rag.call_ollama")
    @patch("ck08.rag.embedding_vectors")
    def test_empty_corpus_refuses_without_model_calls(self, embed, chat):
        result = ask("Nộp hồ sơ định dạng gì?", [], 0.8)
        self.assertEqual(result["reason"], "no_retrieval")
        embed.assert_not_called()
        chat.assert_not_called()


def v2_gen_response(answerable, evidence_ids, answer, *, done_reason="stop"):
    return {"done_reason": done_reason, "message": {"content": json.dumps({
        "answerable": answerable,
        "evidence_ids": evidence_ids,
        "answer": answer,
    })}}


def v2_verify_response(supported, missing_info, *, done_reason="stop"):
    return {"done_reason": done_reason, "message": {"content": json.dumps({
        "supported": supported,
        "missing_info": missing_info,
    })}}


class RagV2Test(unittest.TestCase):
    def setUp(self):
        self.jds = [
            {"chunk_id": "jd-py@1/main", "document_id": "3", "version": "1", "section_id": "main",
             "section": "JD Python tổng hợp", "text": "Yêu cầu Python SQLite FastAPI. §1. Thực tập 8 tuần.", "kind": "jd"},
            {"chunk_id": "jd-java@1/main", "document_id": "4", "version": "1", "section_id": "main",
             "section": "JD Java tổng hợp", "text": "Yêu cầu Java SQL. §1. Thực tập 10 tuần.", "kind": "jd"},
            {"chunk_id": "cv-a@1/main", "document_id": "1", "version": "1", "section_id": "main",
             "section": "CV tổng hợp A", "text": "Dự án tổng hợp số 941.", "kind": "cv"},
        ]

    @patch("ck08.rag.call_ollama")
    @patch("ck08.rag.embedding_vectors")
    def test_v2_blocks_cv_chunks_from_retrieval_and_citation(self, embed, chat):
        authorized = filter_authorized_chunks(self.jds)
        self.assertEqual([c["chunk_id"] for c in authorized], ["jd-py@1/main", "jd-java@1/main"])
        embed.return_value = ([[1, 0], [0.9, 0.1], [0.5, 0.5]], 2)
        chat.side_effect = [
            v2_gen_response(False, [], None),
        ]
        result = ask_v2("Ứng viên CV A làm dự án số mấy?", self.jds, 0.5)
        embed_texts = embed.call_args.args[0]
        self.assertEqual(len(embed_texts), 3)
        self.assertFalse(any("941" in text or "CV tổng hợp A" in text for text in embed_texts[1:]))
        self.assertEqual(result["status"], "insufficient_evidence")
        self.assertEqual(result["citations"], [])

    @patch("ck08.rag.call_ollama")
    @patch("ck08.rag.embedding_vectors", return_value=([[1, 0], [0.9, 0.1], [0.85, 0.2]], 2))
    def test_v2_multi_source_synthesis_and_verifier_pass(self, embed, chat):
        chat.side_effect = [
            v2_gen_response(True, [1, 2], "Tổng số tuần thực tập là 18 tuần (JD Python 8 tuần và JD Java 10 tuần)."),
            v2_verify_response(True, False),
        ]
        results = ask_many_v2(["Tổng số tuần thực tập?"], self.jds, 0.5)
        result = results[0]
        self.assertEqual(result["status"], "answered")
        self.assertEqual(result["reason"], "grounded")
        self.assertEqual([c["chunk_id"] for c in result["citations"]], ["jd-py@1/main", "jd-java@1/main"])

    @patch("ck08.rag.call_ollama")
    @patch("ck08.rag.embedding_vectors", return_value=([[1, 0], [0.9, 0.1], [0.5, 0.5]], 2))
    def test_v2_verifier_refuses_when_missing_info(self, embed, chat):
        chat.side_effect = [
            v2_gen_response(True, [1], "Có nhắc tới Python."),
            v2_verify_response(True, True),
        ]
        result = ask_v2("Mức phụ cấp là bao nhiêu?", self.jds, 0.5)
        self.assertEqual(result["status"], "insufficient_evidence")
        self.assertEqual(result["reason"], "unverified_or_missing_info")
        self.assertIsNone(result["answer"])
        self.assertEqual(result["citations"], [])

    @patch("ck08.rag.call_ollama")
    @patch("ck08.rag.embedding_vectors", return_value=([[1, 0], [0.9, 0.1], [0.5, 0.5]], 2))
    def test_v2_rejects_out_of_range_citation_and_truncation(self, embed, chat):
        chat.return_value = v2_gen_response(True, [99], "Bad ref")
        out_range = ask_v2("Câu hỏi?", self.jds, 0.5)
        self.assertEqual(out_range["reason"], "unverified_citation")
        self.assertEqual(out_range["citations"], [])

        chat.return_value = v2_gen_response(True, [1], "Trunc", done_reason="length")
        truncated = ask_v2("Câu hỏi?", self.jds, 0.5)
        self.assertEqual(truncated["status"], "degraded")
        self.assertEqual(truncated["reason"], "generation_unavailable")

    @patch("ck08.rag.call_ollama")
    @patch("ck08.rag.embedding_vectors", return_value=([[1, 0], [0.4, 0.9], [0.2, 0.98]], 2))
    def test_v2_below_threshold_skips_chat(self, embed, chat):
        result = ask_v2("Câu hỏi?", self.jds, 0.8)
        self.assertEqual(result["reason"], "below_threshold")
        chat.assert_not_called()
