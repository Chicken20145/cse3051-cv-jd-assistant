"""TDD tests for Codex follow-up findings: M8 draft confirmation, OWASP scrypt, and Origin/Referer/Sec-Fetch-Site."""
import base64
import hashlib
import sqlite3

from fastapi.testclient import TestClient

from conftest import auth


def test_m8_tool_create_application_draft_requires_valid_confirmation(env):
    c, t, path, now = env

    # 1. Missing confirmation_token -> 409 CONFIRMATION_REQUIRED and 0 rows created
    missing = c.post("/api/v1/tools/execute", headers=auth(t), json={
        "name": "create_application_draft",
        "arguments": {"job_id": "backend-open", "job_version": 1, "cv_id": 1, "note": "Agent draft"},
    })
    assert missing.status_code == 409
    assert missing.json()["error"]["code"] == "CONFIRMATION_REQUIRED"
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM application_drafts").fetchone()[0] == 0

    # Non-student cannot issue draft confirmation
    assert c.post("/api/v1/application-drafts/confirmations", headers=auth(t, "reviewer"), json={
        "job_id": "backend-open", "job_version": 1, "cv_id": 1, "note": "x",
    }).status_code == 403

    # 2. Issue confirmation bound to CV #1 v1 and note="Nháp A"
    prep = c.post("/api/v1/application-drafts/confirmations", headers=auth(t), json={
        "job_id": "backend-open", "job_version": 1, "cv_id": 1, "note": "Nháp A",
    })
    assert prep.status_code == 201
    tok = prep.json()["confirmation_token"]
    assert prep.json()["action"] == "create_application_draft"
    assert prep.json()["parameters"]["cv_version"] == 1

    # Wrong params (tampered note or job_id) -> 409 INVALID_CONFIRMATION, 0 rows
    tampered = c.post("/api/v1/tools/execute", headers=auth(t), json={
        "name": "create_application_draft",
        "arguments": {
            "job_id": "backend-open", "job_version": 1, "cv_id": 1,
            "note": "Nháp bị sửa", "confirmation_token": tok,
        },
    })
    assert tampered.status_code == 409 and tampered.json()["error"]["code"] == "INVALID_CONFIRMATION"
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM application_drafts").fetchone()[0] == 0

    # 3. CV version changes after confirmation -> stale token fails 409 INVALID_CONFIRMATION
    upd = c.put("/api/v1/cvs/1", headers=auth(t), json={
        "title": "CV v2", "text": "Python FastAPI SQL cập nhật v2", "expected_version": 1,
    })
    assert upd.status_code == 200 and upd.json()["version"] == 2
    stale = c.post("/api/v1/tools/execute", headers=auth(t), json={
        "name": "create_application_draft",
        "arguments": {
            "job_id": "backend-open", "job_version": 1, "cv_id": 1,
            "note": "Nháp A", "confirmation_token": tok,
        },
    })
    assert stale.status_code == 409 and stale.json()["error"]["code"] == "INVALID_CONFIRMATION"
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM application_drafts").fetchone()[0] == 0

    # 4. Expired confirmation -> 409 INVALID_CONFIRMATION
    prep_exp = c.post("/api/v1/application-drafts/confirmations", headers=auth(t), json={
        "job_id": "backend-open", "job_version": 1, "cv_id": 1, "note": "Nháp hết hạn",
    })
    assert prep_exp.status_code == 201
    tok_exp = prep_exp.json()["confirmation_token"]
    now[0] += 301
    expired = c.post("/api/v1/tools/execute", headers=auth(t), json={
        "name": "create_application_draft",
        "arguments": {
            "job_id": "backend-open", "job_version": 1, "cv_id": 1,
            "note": "Nháp hết hạn", "confirmation_token": tok_exp,
        },
    })
    assert expired.status_code == 409 and expired.json()["error"]["code"] == "INVALID_CONFIRMATION"
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM application_drafts").fetchone()[0] == 0

    # 5. Fresh valid confirmation -> 200 draft created (status='draft', never submitted)
    prep_ok = c.post("/api/v1/application-drafts/confirmations", headers=auth(t), json={
        "job_id": "backend-open", "job_version": 1, "cv_id": 1, "note": "Nháp hợp lệ",
    })
    assert prep_ok.status_code == 201
    tok_ok = prep_ok.json()["confirmation_token"]
    ok = c.post("/api/v1/tools/execute", headers=auth(t), json={
        "name": "create_application_draft",
        "arguments": {
            "job_id": "backend-open", "job_version": 1, "cv_id": 1,
            "note": "Nháp hợp lệ", "confirmation_token": tok_ok,
        },
    })
    assert ok.status_code == 200
    assert ok.json()["status"] == "draft" and ok.json()["note"] == "Nháp hợp lệ"
    assert c.get("/api/v1/job-applications", headers=auth(t)).json()["total"] == 0

    # 6. Replay of already-used confirmation token -> 409 INVALID_CONFIRMATION
    replay = c.post("/api/v1/tools/execute", headers=auth(t), json={
        "name": "create_application_draft",
        "arguments": {
            "job_id": "backend-open", "job_version": 1, "cv_id": 1,
            "note": "Nháp hợp lệ", "confirmation_token": tok_ok,
        },
    })
    assert replay.status_code == 409 and replay.json()["error"]["code"] == "INVALID_CONFIRMATION"

    # 7. Session binding: token issued in cookie session A cannot be redeemed in cookie session B
    from app.main import create_app
    app_a = create_app(path, clock=lambda: now[0])
    app_b = create_app(path, clock=lambda: now[0])
    with TestClient(app_a) as ca, TestClient(app_b) as cb:
        reg = ca.post("/api/v1/auth/register", json={
            "username": "draft.sess", "password": "StrongPass123!", "role": "student",
        })
        assert reg.status_code == 201
        csrf_a = reg.json()["csrf_token"]
        cv_a = ca.post("/api/v1/documents", headers={"X-CSRF-Token": csrf_a},
                       json={"kind": "cv", "title": "CV S", "text": "Python FastAPI SQL"}).json()
        p_a = ca.post("/api/v1/application-drafts/confirmations", headers={"X-CSRF-Token": csrf_a}, json={
            "job_id": "backend-open", "job_version": 1, "cv_id": cv_a["id"], "note": "Session A",
        })
        assert p_a.status_code == 201
        tok_a = p_a.json()["confirmation_token"]

        log_b = cb.post("/api/v1/auth/login", json={"username": "draft.sess", "password": "StrongPass123!"})
        assert log_b.status_code == 200
        csrf_b = log_b.json()["csrf_token"]
        cross_sess = cb.post("/api/v1/tools/execute", headers={"X-CSRF-Token": csrf_b}, json={
            "name": "create_application_draft",
            "arguments": {
                "job_id": "backend-open", "job_version": 1, "cv_id": cv_a["id"],
                "note": "Session A", "confirmation_token": tok_a,
            },
        })
        assert cross_sess.status_code == 409 and cross_sess.json()["error"]["code"] == "INVALID_CONFIRMATION"


def test_confirmations_migration_upgrades_legacy_v2_table_idempotently(tmp_path):
    from app.db import connect, initialize

    db_path = tmp_path / "legacy.sqlite3"
    with sqlite3.connect(db_path) as db:
        db.executescript("""
            CREATE TABLE users(id INTEGER PRIMARY KEY, role TEXT NOT NULL, token_hash TEXT NOT NULL UNIQUE, expires_at REAL NOT NULL);
            INSERT INTO users VALUES(1, 'student', 'tok1', 9999999999.0);
            CREATE TABLE confirmations(
                token_hash TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id),
                session_hash TEXT NOT NULL DEFAULT '',
                action TEXT NOT NULL CHECK(action IN ('create_application','apply_catalog_job')),
                parameter_hash TEXT NOT NULL,
                expires_at REAL NOT NULL,
                used INTEGER NOT NULL DEFAULT 0 CHECK(used IN (0,1)),
                result_json TEXT CHECK(result_json IS NULL OR json_valid(result_json))
            );
            INSERT INTO confirmations VALUES('h1', 1, 'sess1', 'apply_catalog_job', 'p1', 9999999999.0, 1, '{"id":1}');
        """)

    initialize(db_path)
    initialize(db_path)  # idempotent second run
    with connect(db_path) as db:
        preserved = db.execute("SELECT session_hash, result_json FROM confirmations WHERE token_hash='h1'").fetchone()
        assert preserved["session_hash"] == "sess1" and preserved["result_json"] == '{"id":1}'
        db.execute(
            "INSERT INTO confirmations(token_hash,user_id,session_hash,action,parameter_hash,expires_at,used,result_json) "
            "VALUES('h2', 1, 'sess1', 'create_application_draft', 'p2', 9999999999.0, 0, NULL)"
        )


def test_owasp_scrypt_parameters_and_legacy_hash_verification():
    from app.auth import SCRYPT_N, SCRYPT_P, SCRYPT_R, hash_password, verify_password

    # Verify OWASP Password Storage Cheat Sheet minimum scrypt table
    meets_owasp = (
        (SCRYPT_N >= 2**17 and SCRYPT_R >= 8 and SCRYPT_P >= 1)
        or (SCRYPT_N >= 2**16 and SCRYPT_R >= 8 and SCRYPT_P >= 2)
        or (SCRYPT_N >= 2**15 and SCRYPT_R >= 8 and SCRYPT_P >= 3)
        or (SCRYPT_N >= 2**14 and SCRYPT_R >= 8 and SCRYPT_P >= 5)
    )
    assert meets_owasp, f"scrypt params N={SCRYPT_N}, r={SCRYPT_R}, p={SCRYPT_P} below OWASP minimum"

    hashed = hash_password("StrongPass123!")
    assert hashed.startswith(f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}$")
    assert verify_password("StrongPass123!", hashed) is True
    assert verify_password("WrongPass123!", hashed) is False

    # Legacy stored hash (N=2**14, r=8, p=1) MUST still verify cleanly
    salt = b"0123456789abcdef"
    legacy_dk = hashlib.scrypt(b"LegacyPass123!", salt=salt, n=2**14, r=8, p=1, dklen=32)
    legacy_stored = (
        f"scrypt${2**14}$8$1$"
        f"{base64.b64encode(salt).decode('ascii')}${base64.b64encode(legacy_dk).decode('ascii')}"
    )
    assert verify_password("LegacyPass123!", legacy_stored) is True
    assert verify_password("NotLegacyPass!", legacy_stored) is False


def test_strict_origin_referer_and_sec_fetch_site_enforcement(env):
    _, _, path, now = env
    from app.main import create_app

    app = create_app(path, clock=lambda: now[0])
    with TestClient(app, base_url="http://127.0.0.1:8000") as c:
        reg = c.post("/api/v1/auth/register", json={
            "username": "origin.tester", "password": "StrongPass123!", "role": "student",
        })
        assert reg.status_code == 201
        csrf = reg.json()["csrf_token"]

        bad_headers_cases = [
            {"Origin": "null"},
            {"Origin": "http://127.0.0.1:9999"},
            {"Origin": "https://127.0.0.1"},
            {"Origin": "https://127.0.0.1:8000"},
            {"Origin": "http://localhost:9999"},
            {"Origin": "not-a-valid-origin"},
            {"Origin": "http://127.0.0.1:notaport"},
            {"Referer": "https://evil.example/attack"},
            {"Referer": "http://127.0.0.1:9999/attack"},
            {"Referer": "https://127.0.0.1/attack"},
            {"Referer": "not-a-valid-referer"},
            {"Sec-Fetch-Site": "cross-site"},
            {"Origin": "http://127.0.0.1:8000", "Sec-Fetch-Site": "cross-site"},
        ]

        # All rejected with 403 on /api/v1/auth/login
        for hdrs in bad_headers_cases:
            r = c.post("/api/v1/auth/login", headers=hdrs,
                       json={"username": "origin.tester", "password": "StrongPass123!"})
            assert r.status_code == 403, f"Login must reject {hdrs}, got {r.status_code}"

        # All rejected with 403 on cookie-authenticated unsafe endpoint even with valid CSRF token
        for hdrs in bad_headers_cases:
            r = c.post("/api/v1/documents", headers={"X-CSRF-Token": csrf, **hdrs},
                       json={"kind": "cv", "title": "CV", "text": "Python FastAPI SQL"})
            assert r.status_code == 403, f"Unsafe endpoint must reject {hdrs}, got {r.status_code}"

        # Valid same-origin and loopback-equivalent (same scheme & port) succeed
        ok_same = c.post("/api/v1/documents", headers={
            "X-CSRF-Token": csrf, "Origin": "http://127.0.0.1:8000", "Sec-Fetch-Site": "same-origin",
        }, json={"kind": "cv", "title": "CV OK 1", "text": "Python FastAPI SQL"})
        assert ok_same.status_code == 201

        ok_loopback = c.post("/api/v1/documents", headers={
            "X-CSRF-Token": csrf, "Origin": "http://localhost:8000",
        }, json={"kind": "cv", "title": "CV OK 2", "text": "Python FastAPI SQL"})
        assert ok_loopback.status_code == 201

        ok_referer = c.post("/api/v1/documents", headers={
            "X-CSRF-Token": csrf, "Referer": "http://localhost:8000/#ho-so",
        }, json={"kind": "cv", "title": "CV OK 3", "text": "Python FastAPI SQL"})
        assert ok_referer.status_code == 201
