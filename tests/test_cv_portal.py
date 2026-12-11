"""TDD tests for CK08 portal API bridge (jobs catalog, profile extraction, CV updates)."""
import io
import json
import sqlite3

import pytest
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from conftest import auth


def make_pdf(text=None, *, encrypt=False):
    writer, buf = PdfWriter(), io.BytesIO()
    page = writer.add_blank_page(width=200, height=200)
    if text:
        font = DictionaryObject({NameObject("/Type"): NameObject("/Font"),
                                 NameObject("/Subtype"): NameObject("/Type1"),
                                 NameObject("/BaseFont"): NameObject("/Helvetica")})
        page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
        stream = DecodedStreamObject()
        stream.set_data(f"BT /F1 12 Tf 10 10 Td ({text}) Tj ET".encode("latin-1"))
        page[NameObject("/Contents")] = stream
    if encrypt:
        writer.encrypt("secret")
    writer.write(buf)
    return buf.getvalue()


def create_cv(client, tokens, text, title="CV"):
    r = client.post("/api/v1/documents", headers=auth(tokens), json={"kind": "cv", "title": title, "text": text})
    assert r.status_code == 201
    return r.json()["id"]


def test_portal_endpoints_require_auth_and_enforce_roles_and_ownership(env):
    c, t, _, _ = env
    pdf = {"file": ("cv.pdf", make_pdf("Python"), "application/pdf")}
    assert c.get("/api/v1/jobs").status_code == 401
    assert c.post("/api/v1/profiles/from-cv", json={"cv_id": 1}).status_code == 401
    assert c.put("/api/v1/cvs/1", json={"title": "T", "text": "X", "expected_version": 1}).status_code == 401
    assert c.post("/api/v1/cvs/1/replace", data={"title": "T", "expected_version": "1"}, files=pdf).status_code == 401
    for role in ("reviewer", "admin"):
        assert c.post("/api/v1/profiles/from-cv", headers=auth(t, role), json={"cv_id": 1}).status_code == 403
        assert c.put("/api/v1/cvs/1", headers=auth(t, role), json={"title": "T", "text": "X", "expected_version": 1}).status_code == 403
        assert c.post("/api/v1/cvs/1/replace", headers=auth(t, role), data={"title": "T", "expected_version": "1"}, files=pdf).status_code == 403
    assert c.post("/api/v1/profiles/from-cv", headers=auth(t), json={"cv_id": 2}).status_code == 403
    assert c.post("/api/v1/profiles/from-cv", headers=auth(t), json={"cv_id": 3}).status_code == 404
    assert c.put("/api/v1/cvs/2", headers=auth(t), json={"title": "T", "text": "X", "expected_version": 1}).status_code == 403
    assert c.put("/api/v1/cvs/3", headers=auth(t), json={"title": "T", "text": "X", "expected_version": 1}).status_code == 404


def test_jobs_catalog_excludes_pending_and_expired_versions_and_paginates(env):
    c, t, path, now = env
    with sqlite3.connect(path) as db:
        sample = db.execute("SELECT data_json FROM job_versions WHERE job_id='backend-open'").fetchone()[0]
        db.execute("INSERT INTO job_versions VALUES('backend-open',2,3,?,'pending_approval',?,'{}')", (now[0] + 86400, sample))
        db.execute("INSERT INTO job_versions VALUES('expired-job',1,3,?,'approved',?,NULL)", (now[0] - 10, sample))
        db.execute("INSERT INTO job_versions VALUES('pending-job',1,3,?,'pending_screening',?,NULL)", (now[0] + 86400, sample))
    r = c.get("/api/v1/jobs?limit=1&offset=0", headers=auth(t))
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 2 and body["limit"] == 1 and body["offset"] == 0 and len(body["items"]) == 1
    assert body["items"][0]["job_id"] == "backend-open" and body["items"][0]["version"] == 1
    assert isinstance(body["items"][0]["job_id"], str) and body["items"][0]["published"] is True
    r2 = c.get("/api/v1/jobs?limit=1&offset=1", headers=auth(t, "reviewer"))
    assert r2.status_code == 200 and [j["job_id"] for j in r2.json()["items"]] == ["data-intern"]
    assert c.get("/api/v1/jobs?limit=0", headers=auth(t)).status_code == 422


def test_profile_from_cv_extracts_labeled_sections_and_strips_personal_info(env, monkeypatch):
    c, t, _, _ = env
    cv_text = ("Giới tính: Nữ\nQuê quán: Hà Nội\nEmail: demo@example.com\nNgành học: Công nghệ thông tin\n"
               "Kỹ năng: Python, FastAPI, SQL\nKinh nghiệm: Xây dựng REST API cho đồ án môn học\nĐịnh hướng: Thực tập lập trình backend")
    cv_id = create_cv(c, t, cv_text)
    monkeypatch.setattr("app.cv_portal.call_ollama", lambda *a, **kw: pytest.fail("Ollama not needed"))
    r = c.post("/api/v1/profiles/from-cv", headers=auth(t), json={"cv_id": cv_id})
    assert r.status_code == 200
    body = r.json()
    assert body["cv_id"] == cv_id and body["cv_version"] == 1 and body["status"] == "ready"
    assert body["method"] == "sections" and body["missing"] == []
    assert body["profile"]["skills"] == "Python, FastAPI, SQL" and body["profile"]["major"] == "Công nghệ thông tin"
    for field, val in body["profile"].items():
        if val:
            assert body["evidence"][field] in cv_text
            assert "Nữ" not in val and "Hà Nội" not in val and "demo@example.com" not in val


def ollama_reply(payload_dict):
    return {"done_reason": "stop", "message": {"content": json.dumps(payload_dict, ensure_ascii=False)}}


def test_profile_from_cv_uses_ollama_for_unlabeled_and_handles_ambiguous_and_overlong(env, monkeypatch):
    c, t, _, _ = env
    cv1 = create_cv(c, t, "Sinh viên ngành Khoa học máy tính. Thành thạo Python và SQL. Muốn thực tập Backend.")
    monkeypatch.setattr("app.cv_portal.call_ollama", lambda _: ollama_reply(
        {"skills": "Python và SQL", "experience": None, "major": "Khoa học máy tính", "interest": "Backend"}))
    r1 = c.post("/api/v1/profiles/from-cv", headers=auth(t), json={"cv_id": cv1})
    assert r1.status_code == 200 and r1.json()["status"] == "ready" and r1.json()["method"] == "ollama"
    assert r1.json()["evidence"]["skills"] == "Python và SQL"

    cv2 = create_cv(c, t, "Sinh viên ngành Kinh tế.")
    monkeypatch.setattr("app.cv_portal.call_ollama", lambda _: ollama_reply(
        {"skills": None, "experience": None, "major": "Kinh tế", "interest": None}))
    r2 = c.post("/api/v1/profiles/from-cv", headers=auth(t), json={"cv_id": cv2})
    assert r2.status_code == 200 and r2.json()["status"] == "needs_information"
    assert r2.json()["missing"] == ["skills_or_experience"] and r2.json()["profile"]["skills"] == ""

    cv3 = create_cv(c, t, "Mô tả chung về quá trình học tập. " * 200)
    monkeypatch.setattr("app.cv_portal.call_ollama", lambda *a, **kw: pytest.fail("Do not silently truncate"))
    r3 = c.post("/api/v1/profiles/from-cv", headers=auth(t), json={"cv_id": cv3})
    assert r3.status_code == 200 and r3.json()["status"] == "analysis_unavailable"


@pytest.mark.parametrize("behavior", [
    lambda _: (_ for _ in ()).throw(TimeoutError("offline")),
    lambda _: {"done_reason": "stop", "message": {"content": "{not-json"}},
    lambda _: ollama_reply({"skills": "Kubernetes", "experience": None, "major": "CNTT", "interest": None}),
])
def test_profile_from_cv_fails_safely_preserving_partial_extraction(env, monkeypatch, behavior):
    c, t, _, _ = env
    cv_id = create_cv(c, t, "Kỹ năng: Python, Git\nHoạt động ngoại khóa: Tham gia câu lạc bộ.")
    monkeypatch.setattr("app.cv_portal.call_ollama", behavior)
    r = c.post("/api/v1/profiles/from-cv", headers=auth(t), json={"cv_id": cv_id})
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "analysis_unavailable" and body["method"] == "ollama"
    assert body["profile"]["skills"] == "Python, Git" and body["evidence"] == {"skills": "Python, Git"}
    assert body["missing"] == ["major_or_interest"]


def test_profile_from_cv_supports_standalone_headings_without_colons(env, monkeypatch):
    c, t, _, _ = env
    cv_id = create_cv(c, t, "GIỚI TÍNH\nNữ\nKỸ NĂNG\nPython, SQL\nNGÀNH HỌC\nCông nghệ thông tin")
    monkeypatch.setattr("app.cv_portal.call_ollama", lambda *a, **kw: pytest.fail("Ollama not needed"))
    r = c.post("/api/v1/profiles/from-cv", headers=auth(t), json={"cv_id": cv_id})
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ready" and body["method"] == "sections" and body["missing"] == []
    assert body["profile"]["skills"] == "Python, SQL" and body["profile"]["major"] == "Công nghệ thông tin"
    assert body["evidence"]["skills"] == "Python, SQL" and body["evidence"]["major"] == "Công nghệ thông tin"


def test_profile_from_cv_captures_multiline_sections_until_pii_and_flags_oversized(env, monkeypatch):
    c, t, _, _ = env
    cv_text = ("Kỹ năng:\nPython\nSQL\nFastAPI\n"
               "Kinh nghiệm: Thực tập Backend\nXây dựng REST API\nGiới tính: Nữ\nQuê quán: Hà Nội\nNgành học: CNTT")
    cv_id = create_cv(c, t, cv_text)
    monkeypatch.setattr("app.cv_portal.call_ollama", lambda *a, **kw: pytest.fail("Ollama not needed"))
    body = c.post("/api/v1/profiles/from-cv", headers=auth(t), json={"cv_id": cv_id}).json()
    assert body["status"] == "ready" and body["method"] == "sections"
    assert body["profile"]["skills"] == "Python\nSQL\nFastAPI" and body["evidence"]["skills"] == "Python\nSQL\nFastAPI"
    assert body["profile"]["experience"] == "Thực tập Backend\nXây dựng REST API"
    assert body["evidence"]["experience"] == "Thực tập Backend\nXây dựng REST API" and body["evidence"]["skills"] in cv_text
    assert "Nữ" not in body["profile"]["experience"] and body["profile"]["major"] == "CNTT"

    long_exp = "Xây dựng dịch vụ Python FastAPI. " * 25
    cv2_text = f"Kỹ năng: Python\nKinh nghiệm:\n{long_exp}\nNgành học: CNTT"
    cv2 = create_cv(c, t, cv2_text)
    body2 = c.post("/api/v1/profiles/from-cv", headers=auth(t), json={"cv_id": cv2}).json()
    exp2 = body2["profile"]["experience"]
    assert body2["status"] == "ready" and exp2 and len(exp2) <= 600 and exp2.endswith(".")
    assert body2["evidence"]["experience"] == exp2 and exp2 in cv2_text

    unbreakable_exp = "A" * 650
    cv3 = create_cv(c, t, f"Kỹ năng: Python\nKinh nghiệm:\n{unbreakable_exp}\nNgành học: CNTT")
    body3 = c.post("/api/v1/profiles/from-cv", headers=auth(t), json={"cv_id": cv3}).json()
    assert body3["status"] == "needs_information" and body3["profile"]["experience"] == ""


def test_profile_from_cv_blocks_bare_pii_from_labeled_personal_lines(env, monkeypatch):
    c, t, _, _ = env
    cv_id = create_cv(c, t, "Giới tính: Nữ\nQuê quán: Hà Nội\nKinh nghiệm: Học Python")

    def malicious_ollama(payload):
        sent = payload["messages"][1]["content"]
        assert "Nữ" not in sent and "Hà Nội" not in sent
        return {"done_reason": "stop", "message": {"content": json.dumps(
            {"skills": "Nữ", "experience": None, "major": "Hà Nội", "interest": None}, ensure_ascii=False)}}

    monkeypatch.setattr("app.cv_portal.call_ollama", malicious_ollama)
    r = c.post("/api/v1/profiles/from-cv", headers=auth(t), json={"cv_id": cv_id})
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "analysis_unavailable" and body["method"] == "ollama"
    assert body["profile"]["experience"] == "Học Python" and body["evidence"] == {"experience": "Học Python"}
    assert body["profile"]["skills"] == "" and body["profile"]["major"] == "" and body["missing"] == ["major_or_interest"]


def test_cv_text_update_and_pdf_replace_increment_version_and_keep_eval_snapshot(env):
    c, t, _, _ = env
    class LocalEval:
        def evaluate(self, cv, jd):
            return {"score": 80, "criteria": [{"criterion": "Python", "label": "met", "cv_evidence": "Python", "explanation": "ok"}],
                    "suggestions": [], "model_id": "fixture", "rubric_version": "v1", "mode": "local"}
    c.app.state.ai = LocalEval()
    ev = c.post("/api/v1/evaluations", headers=auth(t), json={"cv_id": 1, "jd_id": 3})
    assert ev.status_code == 201 and ev.json()["cv_version"] == 1

    upd = c.put("/api/v1/cvs/1", headers=auth(t), json={"title": " CV v2 ", "text": "  Python\r\nFastAPI  ", "expected_version": 1})
    assert upd.status_code == 200 and upd.json()["version"] == 2 and upd.json()["text"] == "Python\nFastAPI"
    assert upd.json()["kind"] == "cv" and upd.json()["owner_id"] == 1
    stale = c.put("/api/v1/cvs/1", headers=auth(t), json={"title": "Stale", "text": "Nope", "expected_version": 1})
    assert stale.status_code == 409 and stale.json()["error"]["code"] == "VERSION_CONFLICT"
    assert c.get("/api/v1/documents/1", headers=auth(t)).json()["version"] == 2

    rep = c.post("/api/v1/cvs/1/replace", headers=auth(t), data={"title": "CV PDF v3", "expected_version": "2"},
                 files={"file": ("new.pdf", make_pdf("Python FastAPI SQL"), "application/pdf")})
    assert rep.status_code == 200 and rep.json()["version"] == 3 and rep.json()["text"] == "Python FastAPI SQL"
    assert c.post("/api/v1/cvs/1/replace", headers=auth(t), data={"title": "Stale PDF", "expected_version": "2"},
                  files={"file": ("old.pdf", make_pdf("Old"), "application/pdf")}).status_code == 409
    assert c.get(f"/api/v1/evaluations/{ev.json()['id']}", headers=auth(t)).json()["cv_version"] == 1


@pytest.mark.parametrize("filename,content,status", [
    ("bad.txt", b"hello", 415), ("fake.pdf", b"not-a-pdf", 422),
    ("big.pdf", b"%PDF-" + b"a" * 2097152, 413), ("scan.pdf", make_pdf(None), 422), ("enc.pdf", make_pdf("Python", encrypt=True), 422),
])
def test_cv_pdf_replace_rejects_invalid_pdf_and_foreign_owner_without_mutation(env, filename, content, status):
    c, t, _, _ = env
    before = c.get("/api/v1/documents/1", headers=auth(t)).json()
    r = c.post("/api/v1/cvs/1/replace", headers=auth(t), data={"title": "Bad", "expected_version": "1"},
               files={"file": (filename, content, "application/pdf")})
    assert r.status_code == status and c.get("/api/v1/documents/1", headers=auth(t)).json() == before
    assert c.post("/api/v1/cvs/2/replace", headers=auth(t), data={"title": "Foreign", "expected_version": "1"},
                  files={"file": ("ok.pdf", make_pdf("Python"), "application/pdf")}).status_code == 403
    assert c.get("/api/v1/documents/2", headers=auth(t, "student_b")).json()["version"] == 1


def test_profile_from_cv_handles_3800_byte_english_cv_wrapped_lines_and_qwen25_model(env, monkeypatch):
    c, t, _, _ = env
    eng_cv = (
        "SYNTHETIC CANDIDATE\nHanoi, Vietnam | +84 900 000 001 | candidate@example.test\n"
        "SUMMARY\nUndergraduate student targeting embedded systems and backend internships.\n"
        "TECHNICAL SKILLS\nArduino C++, ESP32, MQTT, Linux, Raspberry Pi, Python, FastAPI, PostgreSQL, Docker.\n"
        "EDUCATION\nB.Sc. in Computer Science and Engineering (2023 - 2027)\n"
        "WORK EXPERIENCE\n"
        "- Backend Engineering Intern at Synthetic Labs: built telemetry ingestion REST APIs with FastAPI and PostgreSQL.\n"
        "- Designed automated integration test suites and structured logging for sensor data pipelines.\n"
        "- Deployed Dockerized staging services and monitored queue throughput across lab devices.\n"
        + ("- Developed modular test fixtures and hardware integration notes for lab boards.\n" * 40)
    )
    assert len(eng_cv.encode("utf-8")) > 3800
    cv_id = create_cv(c, t, eng_cv, "Synthetic English CV")
    monkeypatch.setattr("app.cv_portal.call_ollama", lambda *a, **kw: pytest.fail("Sections should suffice"))
    body = c.post("/api/v1/profiles/from-cv", headers=auth(t), json={"cv_id": cv_id}).json()
    body_repeat = c.post("/api/v1/profiles/from-cv", headers=auth(t), json={"cv_id": cv_id}).json()
    assert body == body_repeat
    assert body["status"] == "ready" and body["method"] == "sections" and body["missing"] == []
    exp = body["profile"]["experience"]
    assert exp and 200 <= len(exp) <= 600 and len(exp.encode("utf-8")) <= 2000
    assert exp.startswith("- Backend Engineering Intern") and exp.endswith(".")
    assert body["evidence"]["experience"] == exp and exp in eng_cv
    assert "Arduino C++" in body["profile"]["skills"] and "Computer Science" in body["profile"]["major"]
    assert "embedded systems" in body["profile"]["interest"]
    for field, val in body["profile"].items():
        if val:
            assert body["evidence"][field] in eng_cv and "candidate@example.test" not in val

    unlabeled_long = (
        "Email: demo@example.test\n"
        "Undergraduate in Computer Science\nand Engineering with strong Python and FastAPI skills.\n"
        + ("Worked on lab telemetry prototypes and automated testing workflows.\n" * 55)
    )
    assert len(unlabeled_long.encode("utf-8")) > 3800
    cv2 = create_cv(c, t, unlabeled_long, "Long Unlabeled CV")
    seen_models = []

    def fake_ollama(payload):
        seen_models.append(payload["model"])
        return ollama_reply({
            "skills": "Python and FastAPI skills.",
            "experience": "Nonexistent fabricated experience",
            "major": "Computer Science and Engineering",
            "interest": None,
        })

    monkeypatch.setattr("app.cv_portal.call_ollama", fake_ollama)
    body2 = c.post("/api/v1/profiles/from-cv", headers=auth(t), json={"cv_id": cv2}).json()
    assert seen_models == ["qwen2.5:3b"]
    assert body2["status"] == "ready" and body2["method"] == "ollama"
    assert body2["profile"]["skills"] == "Python and FastAPI skills."
    assert body2["profile"]["major"] == "Computer Science\nand Engineering"
    assert body2["evidence"]["major"] in unlabeled_long and body2["profile"]["experience"] == ""


def test_public_jobs_server_filter_and_catalog_apply_snapshot_and_status(env):
    c, t, _, _ = env
    pub = c.get("/api/v1/public/jobs?q=FastAPI&location=Hà Nội")
    assert pub.status_code == 200
    assert pub.json()["total"] == 1 and pub.json()["items"][0]["job_id"] == "backend-open"
    assert c.get("/api/v1/public/jobs?q=NoSuchSkill").json()["total"] == 0

    assert c.post("/api/v1/jobs/backend-open/apply", headers=auth(t, "reviewer"),
                  json={"cv_id": 1, "job_version": 1}).status_code == 403
    assert c.post("/api/v1/jobs/backend-open/apply", headers=auth(t),
                  json={"cv_id": 2, "job_version": 1}).status_code == 403
    assert c.post("/api/v1/jobs/missing-job/apply", headers=auth(t),
                  json={"cv_id": 1, "job_version": 1}).status_code == 404

    prep = c.post("/api/v1/jobs/backend-open/confirmations", headers=auth(t), json={"cv_id": 1, "job_version": 1})
    assert prep.status_code == 201
    tok = prep.json()["confirmation_token"]
    applied = c.post("/api/v1/jobs/backend-open/apply", headers=auth(t),
                     json={"cv_id": 1, "job_version": 1, "confirmation_token": tok})
    assert applied.status_code == 201 and applied.json()["status"] == "submitted"
    app_id = applied.json()["id"]
    # New confirmation for same root job rejected as duplicate
    prep2 = c.post("/api/v1/jobs/backend-open/confirmations", headers=auth(t), json={"cv_id": 1, "job_version": 1})
    assert c.post("/api/v1/jobs/backend-open/apply", headers=auth(t),
                  json={"cv_id": 1, "job_version": 1, "confirmation_token": prep2.json()["confirmation_token"]}).status_code == 409

    stu_apps = c.get("/api/v1/job-applications", headers=auth(t)).json()["items"]
    assert len(stu_apps) == 1 and "cv_text_snapshot" not in stu_apps[0]
    rev_apps = c.get("/api/v1/job-applications", headers=auth(t, "reviewer")).json()["items"]
    assert len(rev_apps) == 1 and rev_apps[0]["cv_text_snapshot"] and rev_apps[0]["id"] == app_id

    assert c.put(f"/api/v1/job-applications/{app_id}/status", headers=auth(t),
                 json={"status": "reviewing"}).status_code == 403
    upd = c.put(f"/api/v1/job-applications/{app_id}/status", headers=auth(t, "reviewer"),
                json={"status": "shortlisted"})
    assert upd.status_code == 200 and upd.json()["status"] == "shortlisted"
    assert c.get("/api/v1/metrics", headers=auth(t, "admin")).json()["application_count"] == 1


def test_job_versions_listing_and_admin_approval_publishes_to_catalog(env):
    c, t, path, now = env
    from datetime import datetime, timezone
    from app.db import connect
    expires = datetime.fromtimestamp(now[0] + 10 * 86400, timezone.utc).isoformat()
    payload = {
        "title": "Thực tập IoT", "employer": "Lab Mẫu", "job_type": "internship",
        "description": "Phát triển thiết bị ESP32.", "requirements": "Biết C++, MQTT.",
        "location": "Hà Nội", "work_mode": "onsite", "expires_at": expires,
        "apply_channel": "internal", "fee": {"status": "no"},
        "salary": {"status": "negotiable"}, "allowance": {"status": "not_stated"},
        "experience": {"status": "not_stated"},
    }
    sub = c.post("/api/v1/job-versions/iot-new", headers=auth(t, "reviewer"), json=payload)
    assert sub.status_code == 201 and sub.json()["published"] is False
    assert c.get("/api/v1/job-versions", headers=auth(t)).status_code == 403
    assert any(j["job_id"] == "iot-new" for j in c.get("/api/v1/job-versions", headers=auth(t, "reviewer")).json()["items"])
    assert c.post("/api/v1/job-versions/iot-new/1/decision", headers=auth(t, "reviewer"),
                  json={"decision": "approved"}).status_code == 403

    # Must pass M9 screening (pending_approval) before admin can approve (A-04)
    with connect(path) as db:
        db.execute(
            "UPDATE job_versions SET state='pending_approval', screening_json=? WHERE job_id='iot-new' AND version=1",
            (json.dumps({"risk_score": 0.1, "threshold": 0.4, "signal_points": {}}),),
        )
    dec = c.post("/api/v1/job-versions/iot-new/1/decision", headers=auth(t, "admin"), json={"decision": "approved"})
    assert dec.status_code == 200 and dec.json()["published"] is True
    pub = c.get("/api/v1/public/jobs?q=ESP32").json()
    assert pub["total"] == 1 and pub["items"][0]["job_id"] == "iot-new"


def test_cv_major_patterns_concise_interest_continued_heading_and_local_ai(env, monkeypatch):
    c, t, _, _ = env
    cv_text = (
        "SUMMARY\nComputer Science and Engineering undergraduate focused on IoT and embedded systems. "
        "Built several lab prototypes across semesters and documented every board revision in detail.\n"
        "SELECTED PROJECTS (CONTINUED)\n- Sensor Hub: ESP32 MQTT\n- Smart Farm: NestJS API\n- Extra: Ignored\n"
        "EDUCATION AND CERTIFICATES\nB.S. in Computer Science and Engineering\nIELTS 6.0\n"
        "SKILLS\nC++, Python, MQTT"
    )
    cv_id = create_cv(c, t, cv_text, "Heading Test CV")
    monkeypatch.setattr("app.cv_portal.call_ollama", lambda *a, **kw: pytest.fail("Sections suffice"))
    b = c.post("/api/v1/profiles/from-cv", headers=auth(t), json={"cv_id": cv_id}).json()
    assert b["status"] == "ready"
    assert b["profile"]["interest"].endswith("embedded systems.")
    assert "Extra" not in b["profile"]["experience"] and "Smart Farm" in b["profile"]["experience"]
    assert "Computer Science" in b["profile"]["major"]

    from app.local_ai import LocalOllamaAI
    ai = LocalOllamaAI(chat_model="qwen2.5:3b", rag_threshold=0.1)
    assert ai.answer("Hỏi bất kỳ?", [])["abstained"] is True
    monkeypatch.setattr("app.local_ai.embedding_vectors", lambda texts: ([[1.0, 0.0]] * len(texts), 2))
    monkeypatch.setattr("app.local_ai.call_ollama", lambda _: ollama_reply({"evidence_id": 1}))
    ans = ai.answer("Nộp file gì?", [{"id": 1, "version": 1, "title": "Quy chế", "text": "Nộp báo cáo định dạng PDF."}])
    assert ans["abstained"] is False and ans["citations"][0]["quote"] == "Nộp báo cáo định dạng PDF."

    monkeypatch.setattr("app.local_ai.call_ollama", lambda _: ollama_reply({
        "criteria": [
            {"criterion": "Python", "label": "met", "cv_evidence": "Python, MQTT", "explanation": "Có ghi rõ."},
            {"criterion": "K8s", "label": "met", "cv_evidence": "Fake K8s", "explanation": "Không có thật."},
        ],
        "suggestions": ["Bổ sung dự án"],
    }))
    ev = ai.evaluate({"text": "Skills: C++, Python, MQTT"}, {"title": "Backend", "text": "Cần Python"})
    assert ev["mode"] == "local" and ev["criteria"][0]["label"] == "met"
    assert ev["criteria"][1]["label"] == "insufficient_evidence" and ev["criteria"][1]["cv_evidence"] == ""
    assert ev["score"] == 50.0


def test_filter_jobs_matches_city_from_full_addresses():
    from app.cv_portal import extract_cities, filter_jobs

    jobs = [
        {"job_id": "j1", "location": "42 đường số 15, phường Thủ Đức, TP.HCM"},
        {"job_id": "j2", "location": "16 Nguyễn Cơ Thạch, TP. Hồ Chí Minh"},
        {"job_id": "j3", "location": "Tòa Techno Park, Gia Lâm, Hà Nội"},
        {"job_id": "j4", "location": "Hà Nội; Hồ Chí Minh"},
        {"job_id": "j5", "location": "278 Võ Nguyên Giáp, TP. Đà Nẵng"},
        {"job_id": "j6", "location": "Toàn quốc (Hà Nội, Hồ Chí Minh và các nhà máy)"},
    ]
    assert extract_cities(jobs[0]["location"]) == ["TP. Hồ Chí Minh"]
    assert extract_cities(jobs[3]["location"]) == ["Hà Nội", "TP. Hồ Chí Minh"]
    assert [j["job_id"] for j in filter_jobs(jobs, location="TP. Hồ Chí Minh")] == ["j1", "j2", "j4", "j6"]
    assert [j["job_id"] for j in filter_jobs(jobs, location="Hà Nội")] == ["j3", "j4", "j6"]
    assert [j["job_id"] for j in filter_jobs(jobs, location="Đà Nẵng")] == ["j5"]


def test_filter_jobs_intern_aliases_partial_city_and_salary():
    from app.cv_portal import filter_jobs

    jobs = [
        {
            "job_id": "j1", "title": "Thực tập sinh Backend", "employer": "AlphaTech",
            "location": "Đống Đa, Hà Nội", "job_type": "internship", "work_mode": "hybrid",
            "salary": {"status": "specified", "min_amount": 3_000_000, "max_amount": 5_000_000},
            "allowance": {"status": "not_stated"}, "experience": {"status": "not_required"},
        },
        {
            "job_id": "j2", "title": "Kỹ sư AI", "employer": "BetaAI",
            "location": "Quận 1, TP. Hồ Chí Minh", "job_type": "fulltime", "work_mode": "remote",
            "salary": {"status": "specified", "min_amount": 12_000_000, "max_amount": 18_000_000},
            "allowance": {"status": "not_stated"}, "experience": {"status": "required"},
        },
        {
            "job_id": "j3", "title": "Thực tập sinh QA", "employer": "GammaQA",
            "location": "278 Võ Nguyên Giáp, TP. Đà Nẵng", "job_type": "internship", "work_mode": "onsite",
            "salary": {"status": "negotiable"}, "allowance": {"status": "not_stated"},
            "experience": {"status": "not_stated"},
        },
    ]
    assert [j["job_id"] for j in filter_jobs(jobs, q="intern")] == ["j1", "j3"]
    assert [j["job_id"] for j in filter_jobs(jobs, q="fresher")] == ["j1", "j3"]
    assert [j["job_id"] for j in filter_jobs(jobs, q="remote")] == ["j2"]
    assert [j["job_id"] for j in filter_jobs(jobs, location="hà")] == ["j1"]
    assert [j["job_id"] for j in filter_jobs(jobs, location="hcm")] == ["j2"]
    assert [j["job_id"] for j in filter_jobs(jobs, salary="Từ 5 triệu")] == ["j1", "j2"]
    assert [j["job_id"] for j in filter_jobs(jobs, salary="10 triệu")] == ["j2"]
    assert [j["job_id"] for j in filter_jobs(jobs, salary="Dưới 5 triệu")] == ["j1"]
    assert [j["job_id"] for j in filter_jobs(jobs, salary="Thỏa thuận")] == ["j3"]
    assert [j["job_id"] for j in filter_jobs(jobs, salary="4 - 13 triệu")] == ["j1", "j2"]


def test_salary_search_malformed_number_keeps_api_available(env):
    client, _, _, _ = env
    baseline = client.get("/api/v1/public/jobs")
    assert baseline.status_code == 200 and baseline.json()["total"] > 0

    result = client.get("/api/v1/public/jobs", params={"salary": "1.2.3"})
    assert result.status_code == 200
    assert result.json()["total"] == baseline.json()["total"]
