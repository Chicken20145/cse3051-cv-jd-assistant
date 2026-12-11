"""Integration regressions for B's final delivery and A's public contracts."""
import importlib.util
import json
from pathlib import Path

import pytest


def test_launcher_uses_project_local_screener_and_fails_closed(tmp_path):
    from app.run import _load_m9
    with pytest.raises(RuntimeError, match="screening"):
        _load_m9(str(tmp_path / "missing.joblib"))


def test_screening_keeps_verified_flags_and_model_provenance(env):
    from app.ck08_jobs import screen_version
    from app.db import connect
    _, _, path, _ = env
    with connect(path) as db:
        original = dict(db.execute("SELECT * FROM job_versions LIMIT 1").fetchone())
        db.execute("UPDATE job_versions SET state='pending_screening' WHERE job_id=? AND version=?", (original['job_id'], original['version']))
    job = {"job_id": original['job_id'], "version": original['version']}
    def screen(j):
        return {**j, "risk_score": .9, "decision": "hold_for_review", "model_id": "ck08-m9-vi-clean-word-v2", "review_flags": [{"code": "declared_candidate_fee", "field": "fee_declared", "evidence": {"ignored": "untrusted"}}]}
    assert screen_version(path, job, screen, .302242) == 'held_for_review'
    with connect(path) as db:
        data = json.loads(db.execute("SELECT screening_json FROM job_versions WHERE job_id=? AND version=?", (job['job_id'],job['version'])).fetchone()[0])
    assert data['model_id'] == 'ck08-m9-vi-clean-word-v2'
    assert data['review_flags'] == [{"code": "declared_candidate_fee", "field": "fee_declared"}]


def test_api_default_uses_locked_dev_threshold(env):
    from app.main import create_app
    from fastapi.testclient import TestClient
    from conftest import auth
    _, tokens, path, now = env
    def recommender(profile, jobs, as_of, *, min_similarity):
        assert min_similarity == .65
        return {"status": "no_match", "results": [], "embedding_model": "fixture", "explanation_model": "fixture"}
    with TestClient(create_app(path, clock=lambda: now[0], recommender=recommender)) as client:
        r = client.post('/api/v1/recommendations', headers=auth(tokens), json={"skills": "Python", "major": "CNTT"})
        assert r.status_code == 200 and r.json()["min_similarity"] == .65


def test_vietnamese_screener_accepts_backend_fee_and_allowance_schema():
    assert importlib.util.find_spec("ck08.m9") is not None, "Vietnamese screener must be in the repo"
    from ck08.m9 import M9Vietnamese, extract_m9_vi_flags
    job = {"job_id": "J1", "version": 1, "title": "Thực tập Python", "description": "Lập trình API",
           "requirements": "Biết Python", "fee": {"status": "yes", "amount": None, "note": "Phí đào tạo"},
           "allowance": {"status": "specified", "min_amount": 3000000, "max_amount": 4000000, "currency": "VND", "period": "month"},
           "apply_channel": "Zalo"}
    assert extract_m9_vi_flags(job)["flag_fee_declared"] == "yes"
    rows = []
    def score(row):
        rows.append(row)
        return .9
    result = M9Vietnamese(.302242, score).screen(job)
    assert result["decision"] == "hold_for_review"
    assert rows[0][1:] == ["yes", "informal"] and "3000000" in rows[0][0]


def test_rag_v2_bridge_preserves_source_identity_and_verifier(monkeypatch):
    from app.local_ai import LocalOllamaAI
    from ck08 import rag
    assert hasattr(rag, "ask_v2"), "Ship B's verified RAG engine"
    calls = []
    def ollama(payload):
        calls.append(payload)
        assert payload["model"] == "fixture-model"
        body = json.loads(payload["messages"][1]["content"])
        assert "PRIVATE" not in json.dumps(body)
        if len(calls) == 1:
            answer = {"answerable": True, "answer": "Đợt thực tập 8 tuần, nộp PDF.", "evidence_ids": [1, 2]}
        else:
            answer = {"supported": True, "missing_info": False}
        return {"done_reason": "stop", "message": {"content": json.dumps(answer)}}
    monkeypatch.setattr(rag, "call_ollama", ollama)
    monkeypatch.setattr(rag, "embedding_vectors", lambda texts: ([[1., 0.]] * len(texts), 2))
    sources = [{"id": 3, "version": 2, "kind": "source", "title": "Thời gian", "text": "Thực tập 8 tuần."},
               {"id": 4, "version": 1, "kind": "jd", "title": "Hồ sơ", "text": "Nộp PDF."},
               {"id": 5, "version": 1, "kind": "cv", "title": "PRIVATE", "text": "PRIVATE"}]
    result = LocalOllamaAI(chat_model="fixture-model", rag_version="v2").answer("Nộp gì, thực tập bao lâu?", sources)
    assert not result["abstained"] and result["model_id"] == "fixture-model" and len(calls) == 2
    assert {(c["document_id"], c["version"], c["quote"]) for c in result["citations"]} == {(3, 2, "Thực tập 8 tuần."), (4, 1, "Nộp PDF.")}


def test_rag_v2_bridge_rejects_forged_chunk(monkeypatch):
    from app.local_ai import LocalOllamaAI
    from ck08 import rag
    monkeypatch.setattr(rag, "ask_v2", lambda *a, **kw: {"status": "answered", "answer": "Forged", "citations": [{"chunk_id": "evil", "excerpt": "Có thật trong tài liệu"}]}, raising=False)
    result = LocalOllamaAI(rag_version="v2").answer("Hỏi?", [{"id": 3, "version": 1, "kind": "source", "title": "Nguồn", "text": "Có thật trong tài liệu"}])
    assert result["abstained"] and result["citations"] == []


def test_rag_chunk_keeps_date_at_boundary(monkeypatch):
    from app.local_ai import LocalOllamaAI
    from ck08 import rag
    fact = "Hạn nộp là ngày 12/01/2027."
    text = "Nội dung tham khảo. " * 31 + fact
    def ask(q, chunks, threshold, **kw):
        assert any(fact in c["text"] for c in chunks)
        assert all(c["text"] in text and len(c["text"]) <= 600 for c in chunks)
        return {"status": "insufficient_evidence"}
    monkeypatch.setattr(rag, "ask_v2", ask)
    LocalOllamaAI(rag_version="v2").answer("Hạn nộp?", [{"id": 1, "version": 1, "kind": "source", "title": "Quy chế", "text": text}])


def test_reranker_runtime_failure_is_explicit(monkeypatch):
    from ck08 import rerank
    from ck08.rerank import rerank_recommendations
    monkeypatch.setattr(rerank, "recommend_many", lambda *a, **kw: [{"status": "ok", "results": [{"job_id": "J1", "version": 1, "title": "T", "similarity": .9}]}])
    def fail(pairs):
        raise RuntimeError("device failure")
    with pytest.raises(rerank.RerankingUnavailable):
        rerank_recommendations({"skills": "Python"}, [{"job_id": "J1", "version": 1}], "2026-12-11T00:00:00Z", min_similarity=.65, score_pairs=fail)


def test_reranker_unavailable_api_returns_controlled_service_error(env):
    from app.main import create_app
    from ck08.rerank import RerankingUnavailable
    from fastapi.testclient import TestClient
    from conftest import auth
    _, tokens, path, now = env
    def unavailable(*args, **kwargs):
        raise RerankingUnavailable('device failure')
    with TestClient(create_app(path, clock=lambda: now[0], recommender=unavailable, recommendation_reranked=True)) as client:
        result = client.post('/api/v1/recommendations', headers=auth(tokens), json={"skills":"Python","major":"CNTT"})
    assert result.status_code == 503
    assert result.json()['error']['code'] == 'RERANKING_UNAVAILABLE'


def test_reranker_keeps_cosine_gating_and_does_not_mutate_order_contract(monkeypatch):
    assert importlib.util.find_spec("ck08.rerank") is not None, "LoRA adapter integration must be explicit"
    from ck08.rerank import rerank_recommendations
    from ck08 import recommend
    monkeypatch.setattr(recommend, "embedding_vectors", lambda t: ([[1., 0.], [.8, .6], [.7, (1-.49)**.5], [.5, (1-.25)**.5]], 2))
    monkeypatch.setattr(recommend, "explain", lambda *a: {"explanation_status": "unavailable", "reason": None, "evidence": None})
    jobs = [{"job_id": j, "version": 1, "title": j, "employer": "E", "requirements": j, "approved": True, "published": True, "expires_at": "2027-01-01T00:00:00Z"} for j in ("J1", "J2", "J3")]
    calls = []
    def scorer(pairs):
        calls.extend(pairs)
        return [.1, .9]
    out = rerank_recommendations({"skills": "Python", "major": "CNTT"}, jobs, "2026-12-11T00:00:00Z", min_similarity=.65, score_pairs=scorer)
    assert [r["job_id"] for r in out["results"]] == ["J2", "J1"]
    assert [r["similarity"] for r in out["results"]] == [.7, .8]
    assert [r["rank"] for r in out["results"]] == [1, 2] and len(calls) == 2
