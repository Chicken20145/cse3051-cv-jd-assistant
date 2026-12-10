"""Regression checks for the A/B profile and explanation contracts."""
import json

import pytest
from fastapi.testclient import TestClient

from conftest import auth


@pytest.mark.parametrize("education", [
    {"status": "recent_graduate", "year": None, "is_final_year": None},
    {"status": "student", "year": 3, "is_final_year": None},
    {"status": "student", "year": None, "is_final_year": None},
    {"status": "student", "year": None, "is_final_year": False},
])
def test_profile_metadata_nulls_survive_api_and_saved_run(env, education):
    from app.main import create_app
    from ck08.recommend import validate_profile_metadata

    _, tokens, path, now = env
    profile = {"skills": "Python", "major": "CNTT", "education": education,
               "work_experience": {"operator": "eq", "months": 0}}

    def recommender(received, jobs, as_of, *, min_similarity):
        validate_profile_metadata(received)
        assert received == profile
        return {"status": "no_match", "results": [],
                "embedding_model": "fixture", "explanation_model": "fixture"}

    with TestClient(create_app(path, clock=lambda: now[0], recommender=recommender)) as client:
        response = client.post("/api/v1/recommendations", headers=auth(tokens), json=profile)
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "no_match"
        assert body["min_similarity"] == 0.70
        assert client.get(f"/api/v1/recommendations/{body['id']}",
                          headers=auth(tokens)).json() == body


@pytest.mark.parametrize("education", [
    {"status": "recent_graduate", "year": 3, "is_final_year": None},
    {"status": "student", "year": 0, "is_final_year": None},
    {"status": "student", "year": None},
])
def test_invalid_education_still_rejected_before_recommendation(env, education):
    client, tokens, _, _ = env
    response = client.post("/api/v1/recommendations", headers=auth(tokens),
                           json={"skills": "Python", "major": "CNTT", "education": education})
    assert response.status_code == 422


@pytest.mark.parametrize(("verdict", "expected"), [
    ({"supported": True}, "grounded"),
    ({"supported": False}, "insufficient_evidence"),
    ({"supported": "true"}, "unavailable"),
    ({"supported": True, "extra": 1}, "unavailable"),
    (TimeoutError("fixture"), "unavailable"),
])
def test_semantic_check_preserves_rank_and_fails_safely(monkeypatch, verdict, expected):
    from ck08 import recommend as module

    calls = []

    def ollama(payload, *args):
        calls.append(payload)
        if "input" in payload:
            return {"embeddings": [[1, 0], [0.8, 0.6]]}
        content = {"profile_excerpt": "Python", "job_excerpt": "Python"}
        if len(calls) == 3:
            assert payload["format"]["required"] == ["supported"]
            context = json.loads(payload["messages"][1]["content"])
            assert context["evidence"]["profile"]["excerpt"] == "Python"
            if isinstance(verdict, Exception):
                raise verdict
            content = verdict
        return {"done_reason": "stop", "message": {"content": json.dumps(content)}}

    monkeypatch.setattr(module, "call_ollama", ollama)
    jobs = [{"job_id": "fixture-job", "version": 1, "title": "Python Intern",
             "employer": "Doanh nghiệp mẫu", "requirements": "Biết Python",
             "approved": True, "published": True, "expires_at": "2027-01-01T00:00:00+07:00"}]
    result = module.recommend({"skills": "Python", "major": "CNTT"}, jobs,
                              "2026-12-05T12:00:00+07:00", min_similarity=0.70)
    item, = result["results"]
    assert (item["job_id"], item["rank"], item["similarity"]) == ("fixture-job", 1, 0.8)
    assert item["explanation_status"] == expected
    assert len(calls) == 3
    if expected != "grounded":
        assert item["reason"] is None and item["evidence"] is None
