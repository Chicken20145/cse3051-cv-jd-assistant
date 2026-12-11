import hashlib
import hmac
import json
import secrets
from urllib.parse import urlparse

from fastapi import HTTPException

from app.db import connect

COOKIE_NAME = "ck08_session"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def fail(status, code, message):
    raise HTTPException(status_code=status, detail={"code": code, "message": message})


def digest(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _effective_port(scheme: str, port: int | None) -> int | None:
    if port is not None:
        return port
    return 443 if scheme == "https" else (80 if scheme == "http" else None)


def _validate_origin_url(raw: str, req_scheme: str, req_host: str, req_port: int | None, *, is_origin: bool):
    val = raw.strip()
    if not val or (is_origin and val.lower() == "null"):
        fail(403, "CSRF_INVALID", "Nguồn yêu cầu không hợp lệ.")
    try:
        parsed = urlparse(val)
        orig_port = _effective_port(parsed.scheme.lower(), parsed.port)
    except ValueError:
        fail(403, "CSRF_INVALID", "Nguồn yêu cầu không hợp lệ.")
    orig_scheme = parsed.scheme.lower()
    orig_host = (parsed.hostname or "").lower()
    if orig_scheme not in ("http", "https") or not orig_host or orig_port is None:
        fail(403, "CSRF_INVALID", "Nguồn yêu cầu không hợp lệ.")
    if is_origin and (parsed.path not in ("", "/") or parsed.query or parsed.fragment or parsed.username or parsed.password):
        fail(403, "CSRF_INVALID", "Nguồn yêu cầu không hợp lệ.")
    same_host = orig_host == req_host or ({orig_host, req_host} <= {"localhost", "127.0.0.1"})
    if orig_scheme != req_scheme or orig_port != req_port or not same_host:
        fail(403, "CSRF_INVALID", "Nguồn yêu cầu không hợp lệ.")


def check_same_origin(request):
    if request is None:
        return
    if (request.headers.get("sec-fetch-site") or "").strip().lower() == "cross-site":
        fail(403, "CSRF_INVALID", "Nguồn yêu cầu không hợp lệ.")
    req_scheme = (request.url.scheme or "").lower()
    req_host = (request.url.hostname or "").lower()
    req_port = _effective_port(req_scheme, request.url.port)
    origin = request.headers.get("origin")
    if origin is not None:
        _validate_origin_url(origin, req_scheme, req_host, req_port, is_origin=True)
        return
    referer = request.headers.get("referer")
    if referer is not None:
        _validate_origin_url(referer, req_scheme, req_host, req_port, is_origin=False)


def verify_csrf(request, user):
    if user.get("auth_type") != "cookie" or request.method.upper() in SAFE_METHODS:
        return
    check_same_origin(request)
    supplied = request.headers.get("x-csrf-token") or ""
    expected = user.get("csrf_token") or ""
    if not expected or not hmac.compare_digest(supplied, expected):
        fail(403, "CSRF_INVALID", "Thiếu hoặc sai mã bảo vệ phiên (CSRF). Hãy tải lại trang.")


def authenticate(path, credential, now, request=None):
    # 1. Explicit Bearer credential (legacy/API clients where bearer_disabled == 0)
    if credential is not None:
        if credential.scheme.lower() != "bearer":
            fail(401, "UNAUTHENTICATED", "Cần thông tin đăng nhập hợp lệ.")
        tok_hash = digest(credential.credentials)
        with connect(path) as db:
            user = db.execute(
                "SELECT id, role, username, bearer_disabled, trusted_curator FROM users WHERE token_hash=? AND expires_at>?",
                (tok_hash, now),
            ).fetchone()
        if user is None or user["bearer_disabled"]:
            fail(401, "UNAUTHENTICATED", "Khóa không hợp lệ, đã hết hạn hoặc đã chuyển sang đăng nhập mật khẩu.")
        return {
            "id": user["id"], "role": user["role"], "username": user["username"],
            "trusted_curator": bool(user["trusted_curator"]),
            "auth_type": "bearer", "session_hash": tok_hash, "csrf_token": None,
        }

    # 2. Server-side session cookie
    raw_cookie = request.cookies.get(COOKIE_NAME) if request is not None else None
    if raw_cookie:
        sess_hash = digest(raw_cookie)
        with connect(path) as db:
            row = db.execute(
                """SELECT s.token_hash, s.csrf_token, s.expires_at, u.id, u.role, u.username, u.trusted_curator
                   FROM sessions s JOIN users u ON u.id = s.user_id
                   WHERE s.token_hash=? AND s.revoked_at IS NULL AND s.expires_at>?""",
                (sess_hash, now),
            ).fetchone()
        if row is not None:
            actor = {
                "id": row["id"], "role": row["role"], "username": row["username"],
                "trusted_curator": bool(row["trusted_curator"]),
                "auth_type": "cookie", "session_hash": row["token_hash"],
                "csrf_token": row["csrf_token"], "session_expires_at": row["expires_at"],
            }
            verify_csrf(request, actor)
            return actor

    fail(401, "UNAUTHENTICATED", "Cần đăng nhập để thực hiện thao tác này.")


def require_role(user, *roles):
    if user["role"] not in roles:
        fail(403, "FORBIDDEN", "Vai trò không được phép thực hiện thao tác này.")


def document(db, doc_id, user, kind=None):
    row = db.execute("SELECT * FROM documents WHERE id=?", (doc_id,)).fetchone()
    if row is None or (kind is not None and row["kind"] != kind):
        fail(404, "NOT_FOUND", "Không tìm thấy tài liệu.")
    if row["kind"] == "cv" and row["owner_id"] != user["id"]:
        fail(403, "FORBIDDEN", "Không được truy cập CV của người khác.")
    return dict(row)


def checked_pair(db, pair, user):
    require_role(user, "student")
    cv = document(db, pair.cv_id, user, "cv")
    jd = document(db, pair.jd_id, user, "jd")
    return cv, jd


def parameter_hash(pair, cv, jd):
    canonical = {"action": "create_application", "cv_id": pair.cv_id,
                 "jd_id": pair.jd_id, "cv_version": cv["version"], "jd_version": jd["version"]}
    return digest(json.dumps(canonical, sort_keys=True, separators=(",", ":")))


def prepare_confirmation(path, pair, user, now):
    with connect(path) as db:
        cv, jd = checked_pair(db, pair, user)
        token = secrets.token_urlsafe(32)
        expires = now + 300
        db.execute(
            "INSERT INTO confirmations(token_hash,user_id,session_hash,action,parameter_hash,expires_at,used,result_json) "
            "VALUES(?,?,?,?,?,?,0,NULL)",
            (digest(token), user["id"], user.get("session_hash", ""), "create_application",
             parameter_hash(pair, cv, jd), expires),
        )
    return {"confirmation_token": token, "action": "create_application",
            "parameters": pair.model_dump(), "expires_at": expires}


def create_application(path, body, user, clock):
    with connect(path) as db:
        # SQLite serializes writers across connections/processes, not just Python threads.
        db.execute("BEGIN IMMEDIATE")
        now = clock()
        cv, jd = checked_pair(db, body, user)
        if not body.confirmation_token:
            fail(409, "CONFIRMATION_REQUIRED", "Hãy xem và xác nhận đúng cặp CV–JD trước khi ghi.")
        confirmation = db.execute("SELECT * FROM confirmations WHERE token_hash=?",
                                  (digest(body.confirmation_token),)).fetchone()
        if (confirmation is None or confirmation["user_id"] != user["id"]
                or (confirmation["session_hash"] and confirmation["session_hash"] != user.get("session_hash", ""))
                or confirmation["used"] or confirmation["expires_at"] <= now
                or confirmation["action"] != "create_application"
                or confirmation["parameter_hash"] != parameter_hash(body, cv, jd)):
            fail(409, "INVALID_CONFIRMATION", "Xác nhận sai, hết hạn, đã dùng hoặc tham số đã đổi.")
        if db.execute("SELECT 1 FROM applications WHERE user_id=? AND cv_id=? AND jd_id=?",
                      (user["id"], body.cv_id, body.jd_id)).fetchone():
            fail(409, "DUPLICATE_APPLICATION", "Cặp CV–JD này đã có bản ghi mô phỏng.")
        cursor = db.execute("INSERT INTO applications(user_id,cv_id,jd_id,created_at) VALUES(?,?,?,?)",
                            (user["id"], body.cv_id, body.jd_id, now))
        db.execute("UPDATE confirmations SET used=1 WHERE token_hash=?", (digest(body.confirmation_token),))
        return {"id": cursor.lastrowid, "user_id": user["id"], "cv_id": body.cv_id,
                "jd_id": body.jd_id, "created_at": now}
