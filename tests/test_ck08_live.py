from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from conftest import auth


REC = "/api/v1/recommendations"
JOBS = "/api/v1/job-versions"
PROFILE = {"skills": "Python", "major": "Công nghệ thông tin"}


def posting(now):
    return {
        "title": "Thực tập Python", "employer": "Doanh nghiệp mẫu",
        "job_type": "internship", "description": "Hỗ trợ làm API.",
        "requirements": "Biết Python.", "location": "Hà Nội", "work_mode": "onsite",
        "expires_at": datetime.fromtimestamp(now, timezone.utc).isoformat(),
        "apply_channel": "internal",
        "fee": {"status": "unknown", "amount": None, "note": None},
        "salary": {"status": "not_stated"}, "allowance": {"status": "not_stated"},
        "experience": {"status": "not_stated"},
    }


def test_recommendation_gate(env):
    c, tokens, _, _ = env
    assert c.post(REC, json=PROFILE).status_code == 401
    assert c.post(REC, headers=auth(tokens, "reviewer"), json=PROFILE).status_code == 403
    for fields in ({"jobs": []}, {"gender": "Nữ"}, {"skills": "Giới tính: nữ, Python"}):
        assert c.post(REC, headers=auth(tokens), json={**PROFILE, **fields}).status_code == 422
    response = c.post(REC, headers=auth(tokens), json={"major": "  "})
    assert response.status_code == 200
    assert response.json()["missing"] == ["skills_or_experience", "major_or_interest"]


def test_live_recommendation_uses_server_catalog_and_preserves_no_reason(env):
    from app.main import create_app

    _, tokens, path, now = env
    observed = []

    def recommend(profile, jobs, as_of, *, min_similarity):
        observed.append((profile, jobs, as_of, min_similarity))
        return {"status": "ok", "embedding_model": "test-embed", "explanation_model": "test-explain",
                "results": [{**{k: jobs[0][k] for k in ("job_id", "version", "title", "employer")},
                             "rank": 1, "similarity": 0.8, "reason": None, "evidence": None,
                             "explanation_status": "insufficient_evidence"}]}

    with TestClient(create_app(path, clock=lambda: now[0], recommender=recommend)) as app:
        latest = posting(now[0] + 60)
        v2 = app.post(JOBS + "/backend-open", json=latest, headers=auth(tokens, "reviewer"))
        assert v2.status_code == 201
        r = app.post(REC, headers=auth(tokens), json=PROFILE)
        assert r.status_code == 200
        payload = r.json()
        assert observed[0][0] == PROFILE
        assert all(job["version"] == 1 and job["approved"] and job["published"] for job in observed[0][1])
        assert observed[0][3] == 0.70
        assert payload["results"][0]["rank"] == 1
        assert payload["results"][0]["reason"] is None
        route = f"{REC}/{payload['id']}"
        assert app.get(route, headers=auth(tokens)).json() == payload
        assert app.get(route, headers=auth(tokens, "student_b")).status_code == 404


def test_invalid_recommendation_output_does_not_return_a_rank(env):
    from app.main import create_app

    _, tokens, path, now = env

    def invalid(*args, **kwargs):
        return {"status": "ok", "embedding_model": "test", "explanation_model": "test",
                "results": [{"job_id": "absent", "version": 1, "title": "x", "employer": "x",
                             "rank": 1, "similarity": .9, "explanation_status": "insufficient_evidence",
                             "reason": None, "evidence": None}]}

    with TestClient(create_app(path, clock=lambda: now[0], recommender=invalid)) as app:
        assert app.post(REC, headers=auth(tokens), json=PROFILE).status_code == 502


@pytest.mark.parametrize("education", [
    {"status": "student", "year": 4, "is_final_year": None},
    {"status": "student", "year": None, "is_final_year": True},
    {"status": "recent_graduate", "year": None, "is_final_year": None},
])
def test_recommendation_preserves_nested_nulls(env, education):
    from app.main import create_app
    from ck08.recommend import validate_profile_metadata

    _, tokens, path, now = env

    def recommend(profile, *_args, **_kwargs):
        validate_profile_metadata(profile)
        assert profile["education"] == education
        return {"status": "no_match", "results": [], "embedding_model": None, "explanation_model": None}

    with TestClient(create_app(path, clock=lambda: now[0], recommender=recommend)) as app:
        response = app.post(REC, headers=auth(tokens), json={**PROFILE, "education": education})
        assert response.status_code == 200


@pytest.mark.parametrize(("score", "version_offset", "expected"), [
    (.49, 0, "pending_approval"), (.5, 0, "held_for_review"),
    (float("nan"), 0, "pending_screening"), (.4, 1, "pending_screening"),
])
def test_screening_waits_for_valid_current_version(env, score, version_offset, expected):
    from app.main import create_app

    _, tokens, path, now = env

    def screen(job):
        assert "approved" not in job and "published" not in job
        return {"job_id": job["job_id"], "version": job["version"] + version_offset, "risk_score": score,
                "decision": "hold_for_review" if score >= .5 else "pass_screening"}

    with TestClient(create_app(path, clock=lambda: now[0], screening=screen, screening_threshold=.5)) as app:
        headers = auth(tokens, "reviewer")
        url = JOBS + "/new-internship"
        latest = posting(now[0] + 3600)
        assert app.post(url, headers=auth(tokens), json=latest).status_code == 403
        assert app.post(url, headers=headers, json={**latest, "approved": True}).status_code == 422
        bad = {**latest, "salary": {"status": "specified", "min_amount": 8, "max_amount": 6}}
        assert app.post(url, headers=headers, json=bad).status_code == 422
        for version in (1, 2):
            response = app.post(url, headers=headers, json=latest)
            assert response.status_code == 201
            result = response.json()
            assert (result["version"], result["state"]) == (version, expected)
            assert result["published"] is False

