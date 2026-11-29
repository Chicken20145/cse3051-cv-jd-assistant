import pytest

from conftest import auth


def test_demo_recommendation_grounded_preserves_sample(env):
    c, t, _, _ = env
    r = c.get("/api/v1/demo/recommendations/grounded", headers=auth(t))
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["as_of"] == "2026-11-24T08:00:00+07:00"
    assert body["min_similarity"] == 0.7
    assert body["eligible_count"] == 2
    assert body["embedding_model"] == "bge-m3:latest"
    assert body["explanation_model"] == "qwen3.5:9b"
    assert body["embedding_dimensions"] == 1024
    assert len(body["results"]) == 1
    item = body["results"][0]
    assert item["job_id"] == "backend-open"
    assert item["title"] == "Thực tập lập trình backend"
    assert item["employer"] == "Doanh nghiệp mẫu D"
    assert item["version"] == 2
    assert item["rank"] == 1
    assert item["similarity"] == 0.816411
    assert item["explanation_status"] == "grounded"
    assert "Python, FastAPI, Git" in item["reason"]
    assert item["evidence"]["profile"]["field"] == "skills"
    assert item["evidence"]["job"]["field"] == "requirements"


def test_demo_recommendation_no_match(env):
    c, t, _, _ = env
    r = c.get("/api/v1/demo/recommendations/no-match", headers=auth(t))
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "no_match"
    assert body["results"] == []
    assert body["eligible_count"] == 2
    assert body["min_similarity"] == 0.9


def test_demo_recommendation_insufficient_evidence_keeps_nulls_and_rank(env):
    c, t, _, _ = env
    r = c.get("/api/v1/demo/recommendations/insufficient-evidence", headers=auth(t))
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["eligible_count"] == 1
    assert body["min_similarity"] == 0.4
    assert len(body["results"]) == 1
    item = body["results"][0]
    assert item["rank"] == 1
    assert item["version"] == 2
    assert item["similarity"] == 0.598807
    assert item["explanation_status"] == "insufficient_evidence"
    assert item["reason"] is None
    assert item["evidence"] is None


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer invalid"}])
def test_demo_recommendation_requires_auth(env, headers):
    c, _, _, _ = env
    r = c.get("/api/v1/demo/recommendations/grounded", headers=headers)
    assert r.status_code == 401


@pytest.mark.parametrize("scenario", ["unknown", "grounded.json", "no_match"])
def test_demo_recommendation_rejects_invalid_scenario(env, scenario):
    c, t, _, _ = env
    r = c.get(f"/api/v1/demo/recommendations/{scenario}", headers=auth(t))
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "VALIDATION_ERROR"


def test_home_page_exposes_recommendation_demo_section(env):
    c, _, _, _ = env
    html = c.get("/").text
    assert "Gợi ý việc làm" in html
    assert "Tình huống mẫu" in html
    assert "rec-result" in html
    assert "innerHTML" not in html


def test_home_page_exposes_live_recommendation_form_and_states(env):
    c, _, _, _ = env
    html = c.get("/").text
    assert 'id="live-rec-form"' in html
    assert 'id="load-live-rec"' in html
    assert 'id="rec-scenario"' in html
    assert 'id="load-rec"' in html
    for field in ("skills", "experience", "major", "interest"):
        assert f'for="{field}"' in html
        assert f'id="{field}"' in html
        assert f'name="{field}"' in html
        assert 'maxlength="600"' in html
    assert 'post("/recommendations"' in html or "post('/recommendations'" in html
    assert "profile_incomplete" in html
    assert "skills_or_experience" in html
    assert "major_or_interest" in html
    assert "no_eligible_jobs" in html
    assert "Chưa có vị trí phù hợp" in html
    assert "embedding_unavailable" in html
    assert "thử lại" in html
    assert "Đang tìm gợi ý" in html
    assert "clearRec()" in html
    assert 'addEventListener("input",clearRec)' in html or "addEventListener('input',clearRec)" in html
    assert 'post("/documents"' in html
    assert "innerHTML" not in html
