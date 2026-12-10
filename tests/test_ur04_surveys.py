"""TDD tests for UR04 (FR-13, FR-14, DR-01, TC-22, TC-23, NFR-04) employment surveys and reports."""
import sqlite3

from conftest import auth


def _add_students(path, extra_ids):
    with sqlite3.connect(path) as db:
        for uid in extra_ids:
            db.execute(
                "INSERT INTO users(id, role, token_hash, expires_at) VALUES(?, 'student', ?, 9999999999)",
                (uid, f"tok-hash-{uid}"),
            )


def test_tc22_latest_valid_pre_deadline_selection_and_unknown_does_not_override(env):
    c, t, path, now = env
    deadline = now[0] + 3600

    # Admin creates survey round with frozen targets [1, 2]
    r = c.post("/api/v1/survey-rounds", headers=auth(t, "admin"), json={
        "code": "KS-2026-Q4", "title": "Khảo sát việc làm K2026", "cohort": "K2026",
        "snapshot_date": "2026-12-10", "deadline_at": deadline, "timezone": "Asia/Ho_Chi_Minh",
        "student_ids": [1, 2],
    })
    assert r.status_code == 201
    rid = r.json()["id"]

    # Reviewer cannot access survey admin endpoints or student responses
    assert c.get(f"/api/v1/survey-rounds/{rid}/report", headers=auth(t, "reviewer")).status_code == 403
    assert c.post(f"/api/v1/survey-rounds/{rid}/responses", headers=auth(t, "reviewer"),
                  json={"employment_status": "employed"}).status_code == 403

    # TC-22: same timestamp before deadline -> response 1 (unemployed), response 2 (employed)
    resp1 = c.post(f"/api/v1/survey-rounds/{rid}/responses", headers=auth(t, "student_a"),
                   json={"employment_status": "unemployed"})
    resp2 = c.post(f"/api/v1/survey-rounds/{rid}/responses", headers=auth(t, "student_a"),
                   json={"employment_status": "employed"})
    assert resp1.status_code == 201 and resp2.status_code == 201
    assert resp2.json()["receipt_seq"] > resp1.json()["receipt_seq"]

    # Subsequent 'unknown' before deadline MUST NOT override prior valid 'employed'
    resp_unk = c.post(f"/api/v1/survey-rounds/{rid}/responses", headers=auth(t, "student_a"),
                      json={"employment_status": "unknown"})
    assert resp_unk.status_code == 201

    # Late response after deadline MUST NOT override prior valid 'employed'
    now[0] = deadline + 60
    resp_late = c.post(f"/api/v1/survey-rounds/{rid}/responses", headers=auth(t, "student_a"),
                       json={"employment_status": "unemployed"})
    assert resp_late.status_code == 201

    rep = c.get(f"/api/v1/survey-rounds/{rid}/report", headers=auth(t, "admin")).json()
    assert rep["employed_count"] == 1
    assert rep["unemployed_count"] == 0
    assert rep["valid_determined_count"] == 1
    assert rep["non_responder_count"] == 1
    assert rep["employment_rate"] == 100.0
    assert rep["valid_response_rate"] == 50.0


def test_tc23_exact_ratios_unknown_nonresponder_and_zero_denominator(env):
    c, t, path, now = env
    _add_students(path, [10, 11, 12])
    deadline = now[0] + 3600

    # Round with 5 eligible targets: 1 employed, 1 unemployed, 1 unknown, 2 non-responders
    r = c.post("/api/v1/survey-rounds", headers=auth(t, "admin"), json={
        "code": "KS-TC23", "title": "Kiểm thử TC-23", "cohort": "K2026",
        "snapshot_date": "2026-12-10", "deadline_at": deadline, "timezone": "Asia/Ho_Chi_Minh",
        "student_ids": [1, 2, 10, 11, 12],
    })
    assert r.status_code == 201
    rid = r.json()["id"]

    assert c.post(f"/api/v1/survey-rounds/{rid}/responses", headers=auth(t, "student_a"),
                  json={"employment_status": "employed"}).status_code == 201
    assert c.post(f"/api/v1/survey-rounds/{rid}/responses", headers=auth(t, "student_b"),
                  json={"employment_status": "unemployed"}).status_code == 201
    # Insert student 10 unknown response before deadline directly via DB (or helper)
    with sqlite3.connect(path) as db:
        db.execute(
            "INSERT INTO survey_responses(round_id, student_id, receipt_seq, employment_status, note, received_at) "
            "VALUES(?, 10, 3, 'unknown', '', ?)",
            (rid, now[0]),
        )

    rep = c.get(f"/api/v1/survey-rounds/{rid}/report", headers=auth(t, "admin")).json()
    assert rep["eligible_count"] == 5
    assert rep["employed_count"] == 1
    assert rep["unemployed_count"] == 1
    assert rep["valid_determined_count"] == 2
    assert rep["unknown_count"] == 1
    assert rep["non_responder_count"] == 2
    assert rep["employment_rate"] == 50.0
    assert rep["valid_response_rate"] == 40.0
    assert rep["employment_rate_display"] == "50.00%"
    assert rep["valid_response_rate_display"] == "40.00%"

    # Anonymized CSV export works
    csv_res = c.get(f"/api/v1/survey-rounds/{rid}/report.csv", headers=auth(t, "admin"))
    assert csv_res.status_code == 200 and "KS-TC23" in csv_res.text and "50.00%" in csv_res.text

    # Zero-denominator round: 2 targets, 0 responses -> employment_rate is None ("Chưa đủ dữ liệu")
    r_zero = c.post("/api/v1/survey-rounds", headers=auth(t, "admin"), json={
        "code": "KS-ZERO", "title": "Mẫu số 0", "cohort": "K2026",
        "snapshot_date": "2026-12-10", "deadline_at": deadline, "timezone": "Asia/Ho_Chi_Minh",
        "student_ids": [1, 2],
    })
    rep_zero = c.get(f"/api/v1/survey-rounds/{r_zero.json()['id']}/report", headers=auth(t, "admin")).json()
    assert rep_zero["employment_rate"] is None
    assert rep_zero["employment_rate_display"] == "Chưa đủ dữ liệu"
    assert rep_zero["valid_response_rate"] == 0.0

    # Close round
    closed = c.post(f"/api/v1/survey-rounds/{rid}/close", headers=auth(t, "admin"))
    assert closed.status_code == 200 and closed.json()["status"] == "closed"

    # Zero-eligible-population round (0 targets): BOTH ratios must be None / "Chưa đủ dữ liệu"
    r_empty = c.post("/api/v1/survey-rounds", headers=auth(t, "admin"), json={
        "code": "KS-EMPTY", "title": "Đối tượng 0", "cohort": "K2026",
        "snapshot_date": "2026-12-10", "deadline_at": deadline, "timezone": "Asia/Ho_Chi_Minh",
        "student_ids": [],
    })
    rep_empty = c.get(f"/api/v1/survey-rounds/{r_empty.json()['id']}/report", headers=auth(t, "admin")).json()
    assert rep_empty["employment_rate"] is None and rep_empty["employment_rate_display"] == "Chưa đủ dữ liệu"
    assert rep_empty["valid_response_rate"] is None and rep_empty["valid_response_rate_display"] == "Chưa đủ dữ liệu"
