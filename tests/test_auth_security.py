"""TDD security and lifecycle tests for username/password auth, sessions, CSRF, and migration."""
import sqlite3
from fastapi.testclient import TestClient

from conftest import auth


def test_public_register_allows_only_student_and_reviewer_and_rejects_escalation(env):
    c, _, path, _ = env
    # Reject admin, unknown role, and extra privilege fields
    for payload in (
        {"username": "wantadmin", "password": "Password123!", "role": "admin"},
        {"username": "wantmod", "password": "Password123!", "role": "moderator"},
        {"username": "extrabool", "password": "Password123!", "role": "student", "is_admin": True},
        {"username": "claimid", "password": "Password123!", "role": "student", "user_id": 1},
    ):
        r = c.post("/api/v1/auth/register", json=payload)
        assert r.status_code in (403, 422), f"Must reject {payload}, got {r.status_code}"

    # Register student succeeds and sets HttpOnly cookie + CSRF token
    r_stu = c.post("/api/v1/auth/register", json={
        "username": "SinhVien.01", "password": "StrongPass123!", "role": "student",
    })
    assert r_stu.status_code == 201, r_stu.text
    body = r_stu.json()
    assert body["user"]["role"] == "student" and body["user"]["username"] == "sinhvien.01"
    assert body["user"]["id"] > 4  # never claims legacy user IDs 1..4
    assert body["csrf_token"]
    assert "ck08_session=" in r_stu.headers.get("set-cookie", "")
    assert "httponly" in r_stu.headers.get("set-cookie", "").lower()

    # Duplicate normalized username rejected
    dup = c.post("/api/v1/auth/register", json={
        "username": "sinhvien.01", "password": "AnotherPass123!", "role": "reviewer",
    })
    assert dup.status_code == 409

    # Register reviewer succeeds
    r_rev = c.post("/api/v1/auth/register", json={
        "username": "nha.tuyendung1", "password": "StrongPass123!", "role": "reviewer",
    })
    assert r_rev.status_code == 201 and r_rev.json()["user"]["role"] == "reviewer"

    # Password stored with scrypt KDF, never plaintext or raw SHA-256
    with sqlite3.connect(path) as db:
        pw_hash = db.execute("SELECT password_hash FROM users WHERE username='sinhvien.01'").fetchone()[0]
    assert pw_hash.startswith("scrypt$") and "StrongPass123!" not in pw_hash


def test_login_session_restore_csrf_throttling_and_password_change_revocation(env):
    c, _, path, now = env
    from app.main import create_app

    # Register user in client 1
    r = c.post("/api/v1/auth/register", json={
        "username": "alice.sv", "password": "OldPassword123!", "role": "student",
    })
    assert r.status_code == 201
    csrf1 = r.json()["csrf_token"]

    # Session restore works with cookie (survives F5)
    sess = c.get("/api/v1/auth/session")
    assert sess.status_code == 200 and sess.json()["user"]["username"] == "alice.sv"

    # Unsafe cookie request without CSRF or with wrong CSRF is rejected 403
    no_csrf = c.post("/api/v1/documents", json={"kind": "cv", "title": "CV", "text": "Python SQL"})
    assert no_csrf.status_code == 403
    bad_csrf = c.post("/api/v1/documents", headers={"X-CSRF-Token": "forged"},
                      json={"kind": "cv", "title": "CV", "text": "Python SQL"})
    assert bad_csrf.status_code == 403
    ok_csrf = c.post("/api/v1/documents", headers={"X-CSRF-Token": csrf1},
                     json={"kind": "cv", "title": "CV", "text": "Python SQL"})
    assert ok_csrf.status_code == 201

    # Second session via separate TestClient
    app2 = create_app(path, clock=lambda: now[0])
    with TestClient(app2) as c2:
        bad_login = c2.post("/api/v1/auth/login", json={"username": "alice.sv", "password": "WrongPassword!"})
        no_user = c2.post("/api/v1/auth/login", json={"username": "nobody.here", "password": "WrongPassword!"})
        assert bad_login.status_code == 401 and no_user.status_code == 401
        assert bad_login.json()["error"]["message"] == no_user.json()["error"]["message"]

        ok_login = c2.post("/api/v1/auth/login", json={"username": "alice.sv", "password": "OldPassword123!"})
        assert ok_login.status_code == 200
        csrf2 = ok_login.json()["csrf_token"]

        # Change password on c2 -> revokes session in c1 and rotates c2 session
        ch = c2.post("/api/v1/auth/change-password", headers={"X-CSRF-Token": csrf2}, json={
            "current_password": "OldPassword123!",
            "new_password": "NewPassword456!",
            "confirm_password": "NewPassword456!",
        })
        assert ch.status_code == 200
        csrf2_new = ch.json()["csrf_token"]
        assert csrf2_new != csrf2
        assert c2.get("/api/v1/auth/session").status_code == 200

        # Old session c1 is immediately revoked
        assert c.get("/api/v1/auth/session").status_code == 401

        # Logout revokes c2 session
        assert c2.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf2_new}).status_code == 200
        assert c2.get("/api/v1/auth/session").status_code == 401

        # Bounded throttling triggers 429 after repeated failures
        statuses = [
            c2.post("/api/v1/auth/login", json={"username": "alice.sv", "password": "BadPassword!"}).status_code
            for _ in range(12)
        ]
        assert 429 in statuses


def test_legacy_migration_preserves_ids_and_cvs_and_disables_bearer(env):
    c, tokens, path, now = env
    from app.auth import provision_user_password
    from app.db import connect, initialize

    # Idempotent initialize/migration runs twice cleanly
    initialize(path)
    initialize(path)

    with connect(path) as db:
        provision_user_password(db, 1, "legacy.sv1", "MigratedPass123!", disable_bearer=True, now=now[0])
        # Second idempotent call updates cleanly without creating duplicate user
        provision_user_password(db, 1, "legacy.sv1", "MigratedPass123!", disable_bearer=True, now=now[0])

    # Old bearer token for user 1 is disabled
    assert c.get("/api/v1/me", headers=auth(tokens, "student_a")).status_code == 401

    # Password login restores exact numeric ID=1 and existing CV #1
    login = c.post("/api/v1/auth/login", json={"username": "legacy.sv1", "password": "MigratedPass123!"})
    assert login.status_code == 200 and login.json()["user"]["id"] == 1
    doc = c.get("/api/v1/documents/1")
    assert doc.status_code == 200 and doc.json()["owner_id"] == 1


def test_od10_public_reviewer_cannot_publish_source_admin_omits_raw_cv_and_register_throttles(env):
    c, tokens, path, now = env
    from app.main import create_app

    # Cross-origin login attempt rejected 403
    bad_orig = c.post("/api/v1/auth/login", headers={"Origin": "https://evil.example"},
                      json={"username": "nobody", "password": "Password123!"})
    assert bad_orig.status_code == 403

    # Publicly self-registered reviewer has trusted_curator=False -> 403 on kind='source'
    app2 = create_app(path, clock=lambda: now[0])
    with TestClient(app2) as c_pub:
        reg = c_pub.post("/api/v1/auth/register", json={
            "username": "pub.recruiter", "password": "StrongPass123!", "role": "reviewer",
        })
        assert reg.status_code == 201
        csrf = reg.json()["csrf_token"]
        src_attempt = c_pub.post("/api/v1/documents", headers={"X-CSRF-Token": csrf}, json={
            "kind": "source", "title": "Fake Regulation", "text": "Giả mạo quy chế thực tập.",
        })
        assert src_attempt.status_code == 403

        # Repeated colliding registration attempts (409 USERNAME_TAKEN) must still throttle -> 429
        reg_codes = [
            c_pub.post("/api/v1/auth/register", json={
                "username": "pub.recruiter", "password": "StrongPass123!", "role": "student",
            }).status_code
            for _ in range(12)
        ]
        assert 429 in reg_codes

    # Privileged admin CAN publish kind='source'
    adm_src = c.post("/api/v1/documents", headers=auth(tokens, "admin"), json={
        "kind": "source", "title": "Quy chế chính thức", "text": "Thực tập tối thiểu 8 tuần.",
    })
    assert adm_src.status_code == 201

    # Admin job-applications moderation view omits raw cv_text_snapshot, while owning reviewer receives it
    tok = c.post("/api/v1/jobs/backend-open/confirmations", headers=auth(tokens, "student_a"),
                 json={"cv_id": 1, "job_version": 1}).json()["confirmation_token"]
    assert c.post("/api/v1/jobs/backend-open/apply", headers=auth(tokens, "student_a"),
                  json={"cv_id": 1, "job_version": 1, "confirmation_token": tok}).status_code == 201
    rev_items = c.get("/api/v1/job-applications", headers=auth(tokens, "reviewer")).json()["items"]
    adm_items = c.get("/api/v1/job-applications", headers=auth(tokens, "admin")).json()["items"]
    assert rev_items and "cv_text_snapshot" in rev_items[0]
    assert adm_items and "cv_text_snapshot" not in adm_items[0]
