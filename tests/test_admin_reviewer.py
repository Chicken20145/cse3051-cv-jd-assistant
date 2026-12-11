"""Tests for upgraded Admin & Reviewer dashboard backend endpoints."""
import json
import sqlite3
import time
from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.main import create_app
from app.seed import seed_demo
from conftest import auth


def job_payload(now_ts, *, title="Thực tập AI", employer="Viện Nghiên Cứu Mở"):
    expires = datetime.fromtimestamp(now_ts + 14 * 86400, timezone.utc).isoformat()
    return {
        "title": title,
        "employer": employer,
        "job_type": "internship",
        "description": "Tham gia xây dựng dịch vụ phân tích dữ liệu.",
        "requirements": "Biết Python, SQL, FastAPI.",
        "location": "Hà Nội",
        "work_mode": "hybrid",
        "expires_at": expires,
        "apply_channel": "internal",
        "fee": {"status": "no"},
        "salary": {"status": "negotiable"},
        "allowance": {"status": "not_stated"},
        "experience": {"status": "not_stated"},
    }


def test_admin_decision_reason_preserves_m9_screening_and_takedown_unpublishes(tmp_path):
    path = tmp_path / "m9.sqlite3"
    tokens = seed_demo(path, tmp_path / "creds.json")
    now = [time.time()]

    def fake_screener(job):
        return {
            "job_id": job["job_id"],
            "version": job["version"],
            "risk_score": 0.82,
            "decision": "hold_for_review",
            "signal_points": {"fee_signal": 40},
        }

    app = create_app(path, clock=lambda: now[0], screening=fake_screener, screening_threshold=0.7)
    with TestClient(app) as c:
        sub = c.post("/api/v1/job-versions/m9-held", headers=auth(tokens, "reviewer"),
                     json=job_payload(now[0], title="Thực tập An ninh", employer="Công ty X"))
        assert sub.status_code == 201 and sub.json()["state"] == "held_for_review"

        # Auth & validation checks
        assert c.post("/api/v1/job-versions/m9-held/1/decision", json={"decision": "approved"}).status_code == 401
        assert c.post("/api/v1/job-versions/m9-held/1/decision", headers=auth(tokens),
                      json={"decision": "approved"}).status_code == 403
        assert c.post("/api/v1/job-versions/m9-held/1/decision", headers=auth(tokens, "reviewer"),
                      json={"decision": "approved"}).status_code == 403
        assert c.post("/api/v1/job-versions/missing/1/decision", headers=auth(tokens, "admin"),
                      json={"decision": "approved"}).status_code == 404
        assert c.post("/api/v1/job-versions/m9-held/1/decision", headers=auth(tokens, "admin"),
                      json={"decision": "rejected", "reason": "x" * 301}).status_code == 422

        # Approve held_for_review with reason; verify M9 screening fields preserved
        t_approve = now[0]
        dec_ok = c.post("/api/v1/job-versions/m9-held/1/decision", headers=auth(tokens, "admin"),
                        json={"decision": "approved", "reason": "  Đã xác minh thông tin  "})
        assert dec_ok.status_code == 200
        assert dec_ok.json() == {
            "job_id": "m9-held", "version": 1, "state": "approved",
            "published": True, "reason": "Đã xác minh thông tin",
        }
        pub = c.get("/api/v1/public/jobs?q=An ninh").json()
        assert pub["total"] == 1 and pub["items"][0]["job_id"] == "m9-held"

        with sqlite3.connect(path) as db:
            raw = db.execute("SELECT screening_json FROM job_versions WHERE job_id='m9-held' AND version=1").fetchone()[0]
        saved = json.loads(raw)
        assert saved["risk_score"] == 0.82
        assert saved["threshold"] == 0.7
        assert saved["signal_points"] == {"fee_signal": 40}
        assert saved["admin_decision"] == {
            "decision": "approved", "reason": "Đã xác minh thông tin",
            "previous_state": "held_for_review", "decided_by": 4, "decided_at": t_approve,
        }

        # Takedown approved -> rejected removes job from /api/v1/public/jobs and preserves M9 fields
        now[0] += 60
        t_reject = now[0]
        dec_down = c.post("/api/v1/job-versions/m9-held/1/decision", headers=auth(tokens, "admin"),
                          json={"decision": "rejected", "reason": "Tạm dừng tuyển"})
        assert dec_down.status_code == 200
        assert dec_down.json() == {
            "job_id": "m9-held", "version": 1, "state": "rejected",
            "published": False, "reason": "Tạm dừng tuyển",
        }
        assert c.get("/api/v1/public/jobs?q=An ninh").json()["total"] == 0

        listed = c.get("/api/v1/job-versions?q=m9-held", headers=auth(tokens, "admin")).json()["items"][0]
        assert listed["state"] == "rejected"
        assert listed["screening"]["risk_score"] == 0.82
        assert listed["screening"]["signal_points"] == {"fee_signal": 40}
        assert listed["screening"]["admin_decision"] == {
            "decision": "rejected", "reason": "Tạm dừng tuyển",
            "previous_state": "approved", "decided_by": 4, "decided_at": t_reject,
        }

        # Takedown seeded job with initially NULL screening_json
        seed_down = c.post("/api/v1/job-versions/backend-open/1/decision", headers=auth(tokens, "admin"),
                           json={"decision": "rejected", "reason": "Hết chỉ tiêu"})
        assert seed_down.status_code == 200 and seed_down.json()["published"] is False
        pub_ids = [j["job_id"] for j in c.get("/api/v1/public/jobs").json()["items"]]
        assert "backend-open" not in pub_ids


def test_job_versions_q_and_state_filters(env):
    c, t, _, now = env
    assert c.get("/api/v1/job-versions", headers=auth(t)).status_code == 403

    sub = c.post("/api/v1/job-versions/ai-lab", headers=auth(t, "reviewer"),
                 json=job_payload(now[0], title="Thực tập AI", employer="Viện Nghiên Cứu Mở"))
    assert sub.status_code == 201

    # Match by job_id, Vietnamese title (case-insensitive), and employer
    r_id = c.get("/api/v1/job-versions?q=ai-lab", headers=auth(t, "reviewer")).json()
    assert r_id["total"] == 1 and r_id["items"][0]["job_id"] == "ai-lab"

    r_title = c.get("/api/v1/job-versions?q=thực tập ai", headers=auth(t, "admin")).json()
    assert r_title["total"] == 1 and r_title["items"][0]["job_id"] == "ai-lab"

    r_emp = c.get("/api/v1/job-versions?q=nghiên cứu mở", headers=auth(t, "admin")).json()
    assert r_emp["total"] == 1 and r_emp["items"][0]["job_id"] == "ai-lab"

    # Combine state + q, multi-state, and pagination with q
    r_combo = c.get("/api/v1/job-versions?state=approved&q=backend", headers=auth(t, "admin")).json()
    assert r_combo["total"] == 1 and r_combo["items"][0]["job_id"] == "backend-open"
    assert c.get("/api/v1/job-versions?state=approved&q=ai-lab", headers=auth(t, "admin")).json()["total"] == 0

    r_multi = c.get("/api/v1/job-versions?state=pending_screening,approved", headers=auth(t, "admin")).json()
    assert r_multi["total"] == 3

    r_page = c.get("/api/v1/job-versions?q=thực tập&limit=1&offset=1", headers=auth(t, "admin")).json()
    assert r_page["total"] == 3 and len(r_page["items"]) == 1


def _confirmed_apply(c, headers, job_id, cv_id, job_version=1):
    tok = c.post(f"/api/v1/jobs/{job_id}/confirmations", headers=headers,
                 json={"cv_id": cv_id, "job_version": job_version}).json()["confirmation_token"]
    return c.post(f"/api/v1/jobs/{job_id}/apply", headers=headers,
                  json={"cv_id": cv_id, "job_version": job_version, "confirmation_token": tok})


def test_job_applications_status_and_job_id_filters(env):
    c, t, _, _ = env
    a1 = _confirmed_apply(c, auth(t, "student_a"), "backend-open", 1).json()["id"]
    a2 = _confirmed_apply(c, auth(t, "student_a"), "data-intern", 1).json()["id"]
    a3 = _confirmed_apply(c, auth(t, "student_b"), "backend-open", 2).json()["id"]

    assert c.put(f"/api/v1/job-applications/{a1}/status", headers=auth(t, "reviewer"),
                 json={"status": "shortlisted"}).status_code == 200
    assert c.put(f"/api/v1/job-applications/{a3}/status", headers=auth(t, "reviewer"),
                 json={"status": "reviewing"}).status_code == 200

    # Student filters (scoped to own applications, no cv_text_snapshot)
    stu_short = c.get("/api/v1/job-applications?status=shortlisted", headers=auth(t, "student_a")).json()["items"]
    assert [x["id"] for x in stu_short] == [a1] and "cv_text_snapshot" not in stu_short[0]
    stu_data = c.get("/api/v1/job-applications?job_id=data-intern", headers=auth(t, "student_a")).json()["items"]
    assert [x["id"] for x in stu_data] == [a2]
    assert c.get("/api/v1/job-applications?status=reviewing", headers=auth(t, "student_a")).json()["items"] == []

    # Reviewer filters (scoped to owned jobs, includes cv_text_snapshot)
    rev_rev = c.get("/api/v1/job-applications?status=reviewing", headers=auth(t, "reviewer")).json()["items"]
    assert [x["id"] for x in rev_rev] == [a3] and rev_rev[0]["cv_text_snapshot"]
    rev_be = c.get("/api/v1/job-applications?job_id=backend-open", headers=auth(t, "reviewer")).json()["items"]
    assert {x["id"] for x in rev_be} == {a1, a3}
    rev_both = c.get("/api/v1/job-applications?job_id=backend-open&status=shortlisted",
                     headers=auth(t, "reviewer")).json()["items"]
    assert [x["id"] for x in rev_both] == [a1]

    # Admin filters (sees all)
    adm_sub = c.get("/api/v1/job-applications?status=submitted&job_id=data-intern",
                    headers=auth(t, "admin")).json()["items"]
    assert [x["id"] for x in adm_sub] == [a2]


def test_admin_overview_permissions_counts_and_table_safety(env):
    c, t, path, now = env
    assert c.get("/api/v1/admin/overview").status_code == 401
    assert c.get("/api/v1/admin/overview", headers=auth(t, "student_a")).status_code == 403
    assert c.get("/api/v1/admin/overview", headers=auth(t, "reviewer")).status_code == 403

    base = c.get("/api/v1/admin/overview", headers=auth(t, "admin"))
    assert base.status_code == 200
    body = base.json()
    assert body["users_by_role"] == {"student": 2, "reviewer": 1, "admin": 1}
    assert body["jobs_by_state"] == {
        "pending_screening": 0, "held_for_review": 0, "pending_approval": 0,
        "needs_info": 0, "approved": 2, "rejected": 0,
    }
    assert body["applications_by_status"] == {"submitted": 0, "reviewing": 0, "shortlisted": 0, "rejected": 0}
    assert body["cv_count"] == 2 and body["jd_doc_count"] == 2 and body["source_doc_count"] == 0
    assert body["total_applications"] == 0 and body["audit_count"] >= 3

    # Mutate documents, jobs, and applications
    assert c.post("/api/v1/documents", headers=auth(t, "reviewer"),
                  json={"kind": "source", "title": "Quy chế", "text": "Hướng dẫn thực tập."}).status_code == 201
    assert c.post("/api/v1/job-versions/new-pending", headers=auth(t, "reviewer"),
                  json=job_payload(now[0])).status_code == 201
    app_id = _confirmed_apply(c, auth(t, "student_a"), "backend-open", 1).json()["id"]
    assert c.put(f"/api/v1/job-applications/{app_id}/status", headers=auth(t, "reviewer"),
                 json={"status": "reviewing"}).status_code == 200

    after = c.get("/api/v1/admin/overview", headers=auth(t, "admin")).json()
    assert after["source_doc_count"] == 1
    assert after["jobs_by_state"]["pending_screening"] == 1
    assert after["jobs_by_state"]["approved"] == 2
    assert after["applications_by_status"]["reviewing"] == 1
    assert after["total_applications"] == 1
    assert after["audit_count"] > body["audit_count"]

    # Safely handles missing job_applications table
    with sqlite3.connect(path) as db:
        db.execute("DROP TABLE job_applications")
    recovered = c.get("/api/v1/admin/overview", headers=auth(t, "admin"))
    assert recovered.status_code == 200
    assert recovered.json()["applications_by_status"] == {
        "submitted": 0, "reviewing": 0, "shortlisted": 0, "rejected": 0,
    }
    assert recovered.json()["total_applications"] == 0
