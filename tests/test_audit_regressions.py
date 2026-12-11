"""TDD regression tests for audited A-01..A-06 defects, FR-05 drafts, and FR-11/TC-19 job declarations."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json

from conftest import auth


def _job_payload(now, *, title="Thực tập Backend", fee_status="no", salary_status="not_stated",
                 allowance_status="not_stated", exp_status="not_stated"):
    expires = datetime.fromtimestamp(now + 30 * 86400, timezone.utc).isoformat()
    fee = {"status": fee_status}
    if fee_status == "yes":
        fee.update({"amount": 100000, "note": "Phí đồng phục"})
    return {
        "title": title, "employer": "Công ty Kiểm thử", "job_type": "internship",
        "description": "Phát triển API Python và kiểm thử tự động.",
        "requirements": "Biết Python, SQL, Git.", "location": "Hà Nội", "work_mode": "hybrid",
        "expires_at": expires, "apply_channel": "internal",
        "fee": fee,
        "salary": {"status": salary_status},
        "allowance": {"status": allowance_status},
        "experience": {"status": exp_status},
    }


def test_a01_catalog_apply_requires_bound_confirmation_and_rejects_cv_version_drift(env):
    c, t, _, _ = env
    # Direct apply without confirmation_token -> 409 CONFIRMATION_REQUIRED
    direct = c.post("/api/v1/jobs/backend-open/apply", headers=auth(t), json={"cv_id": 1, "job_version": 1})
    assert direct.status_code == 409 and direct.json()["error"]["code"] == "CONFIRMATION_REQUIRED"

    # Prepare confirmation bound to CV #1 v1
    prep = c.post("/api/v1/jobs/backend-open/confirmations", headers=auth(t), json={"cv_id": 1, "job_version": 1})
    assert prep.status_code == 201
    tok = prep.json()["confirmation_token"]
    assert prep.json()["parameters"]["cv_version"] == 1

    # Another client edits CV #1 to v2 before confirm-send
    upd = c.put("/api/v1/cvs/1", headers=auth(t), json={
        "title": "CV v2", "text": "Python FastAPI SQL cập nhật v2", "expected_version": 1,
    })
    assert upd.status_code == 200 and upd.json()["version"] == 2

    # Submitting stale v1 confirmation MUST fail with 409 INVALID_CONFIRMATION
    stale = c.post("/api/v1/jobs/backend-open/apply", headers=auth(t), json={
        "cv_id": 1, "job_version": 1, "confirmation_token": tok,
    })
    assert stale.status_code == 409 and stale.json()["error"]["code"] == "INVALID_CONFIRMATION"


def test_a02_one_application_per_student_root_job_and_idempotent_retry(env):
    c, t, path, now = env
    # Create second CV for student_a
    cv2 = c.post("/api/v1/documents", headers=auth(t), json={
        "kind": "cv", "title": "CV 2", "text": "Python FastAPI SQL second CV",
    }).json()

    prep1 = c.post("/api/v1/jobs/backend-open/confirmations", headers=auth(t), json={"cv_id": 1, "job_version": 1}).json()
    first = c.post("/api/v1/jobs/backend-open/apply", headers=auth(t), json={
        "cv_id": 1, "job_version": 1, "confirmation_token": prep1["confirmation_token"],
    })
    assert first.status_code == 201
    orig = first.json()

    # Exact retry with same confirmation token returns original id/created_at (idempotent replay, no duplicate)
    replay = c.post("/api/v1/jobs/backend-open/apply", headers=auth(t), json={
        "cv_id": 1, "job_version": 1, "confirmation_token": prep1["confirmation_token"],
    })
    assert replay.status_code == 200
    assert replay.json()["id"] == orig["id"] and replay.json()["created_at"] == orig["created_at"]

    # Switching to CV #2 for SAME root job -> 409 DUPLICATE_APPLICATION
    prep2 = c.post("/api/v1/jobs/backend-open/confirmations", headers=auth(t), json={
        "cv_id": cv2["id"], "job_version": 1,
    })
    if prep2.status_code == 201:
        dup_cv = c.post("/api/v1/jobs/backend-open/apply", headers=auth(t), json={
            "cv_id": cv2["id"], "job_version": 1, "confirmation_token": prep2.json()["confirmation_token"],
        })
        assert dup_cv.status_code == 409 and dup_cv.json()["error"]["code"] == "DUPLICATE_APPLICATION"
    else:
        assert prep2.status_code == 409 and prep2.json()["error"]["code"] == "DUPLICATE_APPLICATION"

    # Concurrent apply to data-intern produces at most 1 row
    prep_c = c.post("/api/v1/jobs/data-intern/confirmations", headers=auth(t), json={"cv_id": 1, "job_version": 1}).json()

    def send_once(_):
        return c.post("/api/v1/jobs/data-intern/apply", headers=auth(t), json={
            "cv_id": 1, "job_version": 1, "confirmation_token": prep_c["confirmation_token"],
        }).status_code

    with ThreadPoolExecutor(max_workers=4) as pool:
        codes = list(pool.map(send_once, range(4)))
    assert codes.count(201) == 1 and all(code in (200, 201) for code in codes)


def test_a03_a04_version_publication_no_resurrection_and_m9_gates(env):
    c, t, path, now = env
    from app.db import connect

    # Submit v2 of backend-open (no screener configured -> pending_screening)
    sub = c.post("/api/v1/job-versions/backend-open", headers=auth(t, "reviewer"), json=_job_payload(now[0], title="Backend v2"))
    assert sub.status_code == 201 and sub.json()["version"] == 2 and sub.json()["state"] == "pending_screening"

    # A-04: pending_screening cannot be approved directly
    bad_approve = c.post("/api/v1/job-versions/backend-open/2/decision", headers=auth(t, "admin"),
                         json={"decision": "approved", "reason": "Thử duyệt tắt"})
    assert bad_approve.status_code == 409 and bad_approve.json()["error"]["code"] == "SCREENING_REQUIRED"

    # Simulate M9 held_for_review screening evidence on v2
    with connect(path) as db:
        db.execute(
            "UPDATE job_versions SET state='held_for_review', screening_json=? WHERE job_id='backend-open' AND version=2",
            (json.dumps({"risk_score": 0.72, "threshold": 0.4, "signal_points": {"fee_signal": 20}}),),
        )

    # A-04: held_for_review without reason MUST fail
    no_reason = c.post("/api/v1/job-versions/backend-open/2/decision", headers=auth(t, "admin"),
                       json={"decision": "approved"})
    assert no_reason.status_code == 409 and no_reason.json()["error"]["code"] == "REASON_REQUIRED"

    # A-04: held_for_review WITH explicit reason succeeds and preserves M9 evidence
    ok_approve = c.post("/api/v1/job-versions/backend-open/2/decision", headers=auth(t, "admin"),
                        json={"decision": "approved", "reason": "Đã xác minh doanh nghiệp thật, báo nhầm M9."})
    assert ok_approve.status_code == 200 and ok_approve.json()["published"] is True

    # A-03: v2 is now active; applying to superseded v1 MUST fail
    prep_v1 = c.post("/api/v1/jobs/backend-open/confirmations", headers=auth(t), json={"cv_id": 1, "job_version": 1})
    assert prep_v1.status_code in (404, 409)

    # A-03: Rejecting/withdrawing currently published v2 MUST NOT resurrect superseded v1!
    withdraw = c.post("/api/v1/job-versions/backend-open/2/decision", headers=auth(t, "admin"),
                      json={"decision": "rejected", "reason": "Gỡ tin theo yêu cầu doanh nghiệp."})
    assert withdraw.status_code == 200 and withdraw.json()["published"] is False
    pub_ids = [j["job_id"] for j in c.get("/api/v1/public/jobs").json()["items"]]
    assert "backend-open" not in pub_ids


def test_a06_cv_excerpt_rejects_disjoint_quote_after_contact_line_removal(env, monkeypatch):
    c, t, _, _ = env
    cv_text = "Python backend\nEmail: hidden@example.test\nFastAPI và SQL"
    cv = c.post("/api/v1/documents", headers=auth(t), json={"kind": "cv", "title": "CV A06", "text": cv_text}).json()

    def fake_ollama(_payload):
        return {
            "done_reason": "stop",
            "message": {
                "content": json.dumps({
                    "skills": "Python backend\nFastAPI và SQL",  # disjoint in original cv_text!
                    "experience": None,
                    "major": None,
                    "interest": None,
                }, ensure_ascii=False)
            },
        }

    monkeypatch.setattr("app.cv_portal.call_ollama", fake_ollama)
    res = c.post("/api/v1/profiles/from-cv", headers=auth(t), json={"cv_id": cv["id"]})
    assert res.status_code == 200
    body = res.json()
    assert body["method"] == "ollama"
    for field, excerpt in body["evidence"].items():
        assert excerpt in cv_text, f"Evidence for {field} must be contiguous in original cv.text"


def test_fr05_application_drafts_and_fr11_job_drafts(env):
    c, t, _, now = env
    # FR-05: student creates owner-only draft; agent tool create_application_draft never submits
    d = c.post("/api/v1/application-drafts", headers=auth(t), json={
        "job_id": "backend-open", "job_version": 1, "cv_id": 1, "note": "Bản nháp sinh viên",
    })
    assert d.status_code == 201 and d.json()["status"] == "draft"
    draft_id = d.json()["id"]
    assert c.get("/api/v1/job-applications", headers=auth(t)).json()["total"] == 0
    # Foreign student cannot read or delete draft
    assert c.delete(f"/api/v1/application-drafts/{draft_id}", headers=auth(t, "student_b")).status_code in (403, 404)

    # Unconfirmed agent tool call MUST fail 409 CONFIRMATION_REQUIRED without creating a draft
    unconfirmed = c.post("/api/v1/tools/execute", headers=auth(t), json={
        "name": "create_application_draft",
        "arguments": {"job_id": "data-intern", "job_version": 1, "cv_id": 1, "note": "Agent tạo nháp"},
    })
    assert unconfirmed.status_code == 409 and unconfirmed.json()["error"]["code"] == "CONFIRMATION_REQUIRED"

    # Confirmed agent tool call creates draft (never submits)
    draft_conf = c.post("/api/v1/application-drafts/confirmations", headers=auth(t), json={
        "job_id": "data-intern", "job_version": 1, "cv_id": 1, "note": "Agent tạo nháp",
    })
    assert draft_conf.status_code == 201
    tool_d = c.post("/api/v1/tools/execute", headers=auth(t), json={
        "name": "create_application_draft",
        "arguments": {
            "job_id": "data-intern", "job_version": 1, "cv_id": 1,
            "note": "Agent tạo nháp", "confirmation_token": draft_conf.json()["confirmation_token"],
        },
    })
    assert tool_d.status_code == 200 and tool_d.json()["status"] == "draft"
    assert c.get("/api/v1/job-applications", headers=auth(t)).json()["total"] == 0

    # FR-11 / TC-19: reviewer saves incomplete job draft, invalid submit keeps draft intact, all not_stated succeeds
    jd_draft = c.post("/api/v1/job-drafts", headers=auth(t, "reviewer"), json={
        "job_id": "draft-iot-01",
        "payload": {"title": "Thực tập IoT", "salary": {"status": "specified", "min_amount": 10, "max_amount": 5}},
    })
    assert jd_draft.status_code == 201
    jd_draft_id = jd_draft.json()["id"]

    bad_sub = c.post(f"/api/v1/job-drafts/{jd_draft_id}/submit", headers=auth(t, "reviewer"))
    assert bad_sub.status_code == 422
    # Draft still exists after failed submit
    drafts = c.get("/api/v1/job-drafts", headers=auth(t, "reviewer")).json()["items"]
    assert any(item["id"] == jd_draft_id for item in drafts)

    # Update draft with valid payload where salary/allowance/experience are all not_stated -> submits cleanly
    upd_draft = c.post("/api/v1/job-drafts", headers=auth(t, "reviewer"), json={
        "job_id": "draft-iot-01",
        "payload": _job_payload(now[0], title="Thực tập IoT chuẩn", fee_status="unknown",
                                salary_status="not_stated", allowance_status="not_stated", exp_status="not_stated"),
    })
    assert upd_draft.status_code in (200, 201)
    ok_sub = c.post(f"/api/v1/job-drafts/{upd_draft.json()['id']}/submit", headers=auth(t, "reviewer"))
    assert ok_sub.status_code == 201 and ok_sub.json()["job_id"] == "draft-iot-01"
