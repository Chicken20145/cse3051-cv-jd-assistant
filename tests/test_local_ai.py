import pytest
from fastapi.testclient import TestClient

from conftest import auth


def test_local_evaluation_maps_evidence_and_scores_on_server(env, monkeypatch):
    from app import local_ai
    from app.main import create_app

    _, tokens, path, _ = env

    def score(cv, jd, criteria):
        assert "Python" in cv and "Python" in jd
        return {"status": "ok", "model": "qwen3.5:9b", "results": [
            {"verdict": verdict, "evidence": quote, "score": points}
            for verdict, quote, points in (("met", "Python", 1), ("partial", "SQLite", .5),
                                            ("insufficient_evidence", None, None))]}

    monkeypatch.setattr(local_ai, "score_pair", score)
    with TestClient(create_app(path, ai=local_ai)) as client:
        response = client.post("/api/v1/evaluations", json={"cv_id": 1, "jd_id": 3}, headers=auth(tokens))
    assert response.status_code == 201
    result = response.json()["result"]
    assert result["score"] == 50 and result["mode"] == "local"
    assert [item["cv_evidence"] for item in result["criteria"]] == ["Python", "SQLite", ""]


@pytest.mark.parametrize("outcome, code", [("answered", 200), ("insufficient_evidence", 200), ("degraded", 503)])
def test_local_answer_uses_only_authorized_documents(env, monkeypatch, outcome, code):
    from app import local_ai
    from app.main import create_app

    _, tokens, path, _ = env

    def ask(question, chunks, threshold):
        assert {item["document_id"] for item in chunks} == {3, 4}
        assert question == "Thời gian thực tập Python?" and threshold == .40
        return {"status": outcome, "answer_model": "qwen3.5:9b", "citations": [
            {**chunks[0], "excerpt": "Thực tập 8 tuần."}] if outcome == "answered" else []}

    monkeypatch.setattr(local_ai, "ask", ask)
    with TestClient(create_app(path, ai=local_ai)) as client:
        response = client.post("/api/v1/answers", json={"question": "Thời gian thực tập Python?"}, headers=auth(tokens))
    assert response.status_code == code
    if outcome == "answered":
        assert response.json()["citations"] == [
            {"document_id": 3, "version": 1, "section": "document", "quote": "Thực tập 8 tuần."}]
    elif outcome == "insufficient_evidence":
        assert response.json()["abstained"] and not response.json()["citations"]


def test_local_ai_rejects_oversized_inputs_without_calling_model(env):
    from app import local_ai
    from app.main import create_app

    _, tokens, path, _ = env
    with TestClient(create_app(path, ai=local_ai)) as client:
        headers = auth(tokens)
        saved = client.post("/api/v1/documents", json={"kind": "cv", "title": "CV dài", "text": "x" * 4100},
                            headers=headers)
        assert saved.status_code == 201
        for operation, payload in [("evaluations", {"cv_id": saved.json()["id"], "jd_id": 3}),
                                   ("answers", {"question": "a" * 1010})]:
            response = client.post(f"/api/v1/{operation}", json=payload, headers=headers)
            assert response.status_code == 422
            assert response.json()["error"]["code"] == "AI_INPUT_TOO_LONG"
