import sqlite3

import pytest
from fastapi.testclient import TestClient

from conftest import auth


def test_expired_credential_cannot_authenticate(env):
    c, t, _, now = env
    now[0] += 8 * 86400
    assert c.get("/api/v1/me", headers=auth(t)).status_code == 401


@pytest.mark.parametrize("result", ["not-json", {}, {"score": 101},
    {"score": 80, "criteria": [{"criterion": "Python", "label": "met", "cv_evidence": "Invented achievement", "explanation": "match"}],
     "suggestions": [], "model_id": "fixture", "rubric_version": "v1", "mode": "local"}])
def test_invalid_ai_result_never_persists(env, result):
    c, t, path, _ = env
    class Service:
        def evaluate(self, cv, jd):
            return result
    c.app.state.ai = Service()
    assert c.post("/api/v1/evaluations", headers=auth(t), json={"cv_id": 1, "jd_id": 3}).status_code == 502
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM evaluations").fetchone()[0] == 0


def test_local_ai_contract_persists_versions_without_requiring_model_in_tests(env):
    c, t, _, _ = env
    class LocalService:
        def evaluate(self, cv, jd):
            assert cv["id"] == 1 and jd["id"] == 3
            return {"score": 80, "criteria": [{"criterion": "Python", "label": "met", "cv_evidence": "Python", "explanation": "Evidence quoted"}],
                    "suggestions": [], "model_id": "test-only-provider", "rubric_version": "draft-v1", "mode": "local"}
    c.app.state.ai = LocalService()
    r = c.post("/api/v1/evaluations", headers=auth(t), json={"cv_id": 1, "jd_id": 3})
    assert r.status_code == 201
    assert r.json()["cv_version"] == r.json()["jd_version"] == 1
    assert c.get(f'/api/v1/evaluations/{r.json()["id"]}', headers=auth(t)).json() == r.json()
    assert c.get(f'/api/v1/evaluations/{r.json()["id"]}', headers=auth(t, "student_b")).status_code == 403


def test_evaluation_keeps_original_versions_when_source_changes(env):
    c, t, path, _ = env
    class LocalService:
        def evaluate(self, cv, jd):
            return {"score": 50, "criteria": [{"criterion": "Python", "label": "met", "cv_evidence": "Python", "explanation": "quoted"}],
                    "suggestions": [], "model_id": "fixture", "rubric_version": "v1", "mode": "local"}
    c.app.state.ai = LocalService()
    created = c.post("/api/v1/evaluations", headers=auth(t), json={"cv_id": 1, "jd_id": 3}).json()
    with sqlite3.connect(path) as db:
        db.execute("UPDATE documents SET version=2,text='Changed synthetic CV' WHERE id=1")
    saved = c.get(f'/api/v1/evaluations/{created["id"]}', headers=auth(t)).json()
    assert saved["cv_version"] == 1
    assert saved["result"] == created["result"]


@pytest.mark.parametrize("error", [TimeoutError, ConnectionError])
def test_provider_failure_is_safe(env, error):
    c, t, _, _ = env
    class Offline:
        def evaluate(self, cv, jd):
            raise error("Do not expose private provider details")
    c.app.state.ai = Offline()
    r = c.post("/api/v1/evaluations", headers=auth(t), json={"cv_id": 1, "jd_id": 3})
    assert r.status_code == 503
    assert "private provider" not in r.text


def test_fabricated_citation_is_rejected(env):
    c, t, _, _ = env
    class BadCitation:
        def answer(self, question, sources):
            return {"answer": "Made up", "abstained": False, "model_id": "fixture", "mode": "local",
                    "citations": [{"document_id": 3, "version": 1, "section": "document", "quote": "Not present"}]}
    c.app.state.ai = BadCitation()
    assert c.post("/api/v1/answers", headers=auth(t), json={"question": "policy?"}).status_code == 502


@pytest.mark.parametrize("mode,extra,status", [("cloud", {}, 503),
    ("local", {"tool_call": {"name": "create_application", "arguments": {"cv_id": 1, "jd_id": 3}}}, 502)])
def test_provider_cannot_enable_cloud_or_invoke_writes(env, mode, extra, status):
    c, t, path, _ = env
    class Service:
        def evaluate(self, cv, jd):
            return {"score": 50, "criteria": [{"criterion": "Python", "label": "met", "cv_evidence": "Python", "explanation": "quoted"}],
                    "suggestions": [], "model_id": "fixture", "rubric_version": "v1", "mode": mode, **extra}
    c.app.state.ai = Service()
    assert c.post("/api/v1/evaluations", headers=auth(t), json={"cv_id": 1, "jd_id": 3}).status_code == status
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM applications").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM evaluations").fetchone()[0] == 0


def test_unknown_source_section_is_not_accepted_as_verified(env):
    c, t, _, _ = env
    class Service:
        def answer(self, question, sources):
            return {"answer": "8 tuần", "abstained": False, "model_id": "fixture", "mode": "local",
                    "citations": [{"document_id": 3, "version": 1, "section": "invented-section", "quote": "Thực tập 8 tuần"}]}
    c.app.state.ai = Service()
    assert c.post("/api/v1/answers", headers=auth(t), json={"question": "policy?"}).status_code == 502


def test_reference_quoted_answer_and_explicit_abstention(env):
    c, t, _, _ = env
    class LocalAnswer:
        def answer(self, question, sources):
            assert all(s["kind"] != "cv" for s in sources)
            return {"answer": "8 tuần", "abstained": False, "model_id": "fixture", "mode": "local",
                    "citations": [{"document_id": 3, "version": 1, "section": "document", "quote": "Thực tập 8 tuần"}]}
    c.app.state.ai = LocalAnswer()
    assert c.post("/api/v1/answers", headers=auth(t), json={"question": "policy?"}).status_code == 200


def test_data_checks_cover_four_error_classes_and_seed_is_reproducible():
    from app.data_quality import validate_rows
    from app.seed import dataset
    assert dataset(3051) == dataset(3051)
    rows = [dict(zip(("id", "owner_id", "kind", "title", "text", "version"), row)) for row in dataset()]
    assert validate_rows(rows, {1, 2, 3, 4}) == []
    rows[0]["title"] = ""
    rows[1]["id"] = rows[0]["id"]
    rows[2]["kind"] = "invalid"
    rows[3]["owner_id"] = 999
    assert {e["code"] for e in validate_rows(rows, {1, 2, 3, 4})} == {"missing", "duplicate", "domain", "reference"}


def test_admin_statistics_match_hand_counted_smoke_fixture(env):
    c, t, _, _ = env
    assert c.get("/api/v1/metrics", headers=auth(t)).status_code == 403
    r = c.get("/api/v1/metrics", headers=auth(t, "admin"))
    assert r.status_code == 200
    assert r.json() == {"cv_count": 2, "jd_count": 2, "application_count": 0, "unit": "records"}


def test_web_demo_is_served(env):
    r = env[0].get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]


def test_pr_size_counts_both_added_and_deleted_lines():
    from scripts.check_pr_size import changed_lines
    assert changed_lines("100\t99\tapp/a.py\n") == 199
    assert changed_lines("100\t100\tapp/a.py\n") == 200
    with pytest.raises(ValueError):
        changed_lines("-\t-\tdocument.docx\n")
