"""Password authentication (scrypt), server-side sessions, CSRF protection, and account migration."""
import base64
import hashlib
import hmac
import secrets
from typing import Annotated, Literal

from fastapi import FastAPI, Request, Response
from pydantic import Field, StringConstraints

from app.db import connect
from app.models import StrictModel
from app.security import COOKIE_NAME, check_same_origin, digest, fail

SCRYPT_N = 2**15
SCRYPT_R = 8
SCRYPT_P = 3
SCRYPT_MAXMEM = 64 * 1024 * 1024
SCRYPT_DKLEN = 32
SESSION_TTL = 8 * 3600
THROTTLE_WINDOW = 300
THROTTLE_MAX_ATTEMPTS = 10

Username = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{2,39}$")]
Password = Annotated[str, Field(min_length=8, max_length=128)]


class RegisterInput(StrictModel):
    username: Username
    password: Password
    role: Literal["student", "reviewer"]


class LoginInput(StrictModel):
    username: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    password: Annotated[str, Field(min_length=1, max_length=128)]


class ChangePasswordInput(StrictModel):
    current_password: Annotated[str, Field(min_length=1, max_length=128)]
    new_password: Password
    confirm_password: Password


def normalize_username(raw: str) -> str:
    return raw.strip().lower()


def _scrypt_maxmem(n: int, r: int) -> int:
    return max(SCRYPT_MAXMEM, 128 * n * r * 2)


def hash_password(password: str) -> str:
    if not password or not password.strip():
        raise ValueError("Password must not be blank")
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(
        password.encode("utf-8"), salt=salt,
        n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, maxmem=SCRYPT_MAXMEM, dklen=SCRYPT_DKLEN,
    )
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${base64.b64encode(salt).decode('ascii')}${base64.b64encode(dk).decode('ascii')}"


def verify_password(password: str, stored: str | None) -> bool:
    if not stored or not stored.startswith("scrypt$"):
        # Constant-time dummy work to equalize timing when user has no password
        hashlib.scrypt(
            password.encode("utf-8"), salt=b"0" * 16,
            n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, maxmem=SCRYPT_MAXMEM, dklen=SCRYPT_DKLEN,
        )
        return False
    try:
        _, n_s, r_s, p_s, salt_b64, dk_b64 = stored.split("$", 5)
        n, r, p = int(n_s), int(r_s), int(p_s)
        if n <= 1 or (n & (n - 1)) != 0 or n > 2**20 or not (1 <= r <= 32) or not (1 <= p <= 16):
            return False
        salt = base64.b64decode(salt_b64.encode("ascii"))
        expected = base64.b64decode(dk_b64.encode("ascii"))
        actual = hashlib.scrypt(
            password.encode("utf-8"), salt=salt,
            n=n, r=r, p=p, maxmem=_scrypt_maxmem(n, r), dklen=len(expected),
        )
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def provision_user_password(db, user_id: int, username: str, password: str, *, disable_bearer: bool = True, now: float = 0.0):
    """Operator-only idempotent provisioning for an existing numeric user ID (preserves ID and owned data)."""
    norm = normalize_username(username)
    row = db.execute("SELECT id, role FROM users WHERE id=?", (user_id,)).fetchone()
    if row is None:
        raise ValueError(f"User ID {user_id} not found")
    conflict = db.execute("SELECT id FROM users WHERE lower(username)=? AND id!=?", (norm, user_id)).fetchone()
    if conflict is not None:
        raise ValueError(f"Username '{norm}' is already assigned to user #{conflict['id']}")
    pw_hash = hash_password(password)
    db.execute(
        "UPDATE users SET username=?, password_hash=?, password_updated_at=?, bearer_disabled=? WHERE id=?",
        (norm, pw_hash, now, 1 if disable_bearer else 0, user_id),
    )
    return {"id": row["id"], "role": row["role"], "username": norm, "bearer_disabled": bool(disable_bearer)}


def _check_throttle(db, bucket: str, now: float):
    db.execute("DELETE FROM auth_attempts WHERE attempted_at<?", (now - THROTTLE_WINDOW,))
    count = db.execute(
        "SELECT COUNT(*) FROM auth_attempts WHERE bucket=? AND attempted_at>=?",
        (bucket, now - THROTTLE_WINDOW),
    ).fetchone()[0]
    if count >= THROTTLE_MAX_ATTEMPTS:
        fail(429, "RATE_LIMITED", "Thử quá nhiều lần. Vui lòng đợi vài phút rồi thử lại.")


def _record_attempt(db, bucket: str, now: float):
    db.execute("INSERT INTO auth_attempts(bucket, attempted_at) VALUES(?, ?)", (bucket, now))


def _create_session(db, user_id: int, now: float):
    raw_token = secrets.token_urlsafe(32)
    csrf_token = secrets.token_urlsafe(24)
    expires_at = now + SESSION_TTL
    db.execute(
        "INSERT INTO sessions(token_hash, user_id, csrf_token, created_at, expires_at, revoked_at) VALUES(?,?,?,?,?,NULL)",
        (digest(raw_token), user_id, csrf_token, now, expires_at),
    )
    return raw_token, csrf_token, expires_at


def _set_session_cookie(response: Response, request: Request, raw_token: str):
    is_https = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    response.set_cookie(
        key=COOKIE_NAME,
        value=raw_token,
        max_age=SESSION_TTL,
        httponly=True,
        samesite="lax",
        secure=is_https,
        path="/",
    )


def register_auth(api: FastAPI, path, User, clock):
    @api.post("/api/v1/auth/register", status_code=201, tags=["Identity"])
    def register(body: RegisterInput, request: Request, response: Response):
        check_same_origin(request)
        if not body.password.strip():
            fail(422, "VALIDATION_ERROR", "Mật khẩu không được chỉ chứa khoảng trắng.")
        norm = normalize_username(body.username)
        now = clock()
        client_ip = request.client.host if request.client else "local"
        bucket = f"reg:{client_ip}"
        pw_hash = hash_password(body.password)
        with connect(path) as db:
            db.execute("BEGIN IMMEDIATE")
            _check_throttle(db, bucket, now)
            _record_attempt(db, bucket, now)
            if db.execute("SELECT 1 FROM users WHERE lower(username)=?", (norm,)).fetchone():
                db.commit()
                fail(409, "USERNAME_TAKEN", "Tên đăng nhập đã tồn tại. Vui lòng chọn tên khác.")
            sentinel_hash = digest("pw-only:" + secrets.token_urlsafe(24))
            cur = db.execute(
                "INSERT INTO users(role, token_hash, expires_at, username, password_hash, password_updated_at, bearer_disabled, trusted_curator) "
                "VALUES(?, ?, ?, ?, ?, ?, 1, 0)",
                (body.role, sentinel_hash, now + 365 * 86400, norm, pw_hash, now),
            )
            uid = cur.lastrowid
            raw_token, csrf_token, expires_at = _create_session(db, uid, now)
        request.state.actor = uid
        _set_session_cookie(response, request, raw_token)
        return {
            "user": {"id": uid, "role": body.role, "username": norm, "trusted_curator": False},
            "csrf_token": csrf_token,
            "expires_at": expires_at,
        }

    @api.post("/api/v1/auth/login", tags=["Identity"])
    def login(body: LoginInput, request: Request, response: Response):
        check_same_origin(request)
        norm = normalize_username(body.username)
        now = clock()
        client_ip = request.client.host if request.client else "local"
        bucket = f"login:{client_ip}:{norm}"
        with connect(path) as db:
            db.execute("BEGIN IMMEDIATE")
            _check_throttle(db, bucket, now)
            row = db.execute(
                "SELECT id, role, username, password_hash, trusted_curator FROM users WHERE lower(username)=?",
                (norm,),
            ).fetchone()
            ok = verify_password(body.password, row["password_hash"] if row else None)
            if row is None or not ok:
                _record_attempt(db, bucket, now)
                db.commit()
                fail(401, "INVALID_CREDENTIALS", "Tên đăng nhập hoặc mật khẩu không đúng.")
            db.execute("DELETE FROM auth_attempts WHERE bucket=?", (bucket,))
            raw_token, csrf_token, expires_at = _create_session(db, row["id"], now)
        request.state.actor = row["id"]
        _set_session_cookie(response, request, raw_token)
        return {
            "user": {"id": row["id"], "role": row["role"], "username": row["username"],
                     "trusted_curator": bool(row["trusted_curator"])},
            "csrf_token": csrf_token,
            "expires_at": expires_at,
        }

    @api.get("/api/v1/auth/session", tags=["Identity"])
    def get_session(user: User):
        return {
            "authenticated": True,
            "user": {"id": user["id"], "role": user["role"], "username": user.get("username"),
                     "trusted_curator": bool(user.get("trusted_curator"))},
            "csrf_token": user.get("csrf_token"),
            "expires_at": user.get("session_expires_at"),
        }

    @api.post("/api/v1/auth/logout", tags=["Identity"])
    def logout(user: User, response: Response):
        now = clock()
        if user.get("auth_type") == "cookie" and user.get("session_hash"):
            with connect(path) as db:
                db.execute("UPDATE sessions SET revoked_at=? WHERE token_hash=?", (now, user["session_hash"]))
        response.delete_cookie(key=COOKIE_NAME, path="/")
        return {"ok": True}

    @api.post("/api/v1/auth/change-password", tags=["Identity"])
    def change_password(body: ChangePasswordInput, user: User, request: Request, response: Response):
        if not body.new_password.strip():
            fail(422, "VALIDATION_ERROR", "Mật khẩu mới không được để trống.")
        if body.new_password != body.confirm_password:
            fail(422, "PASSWORD_MISMATCH", "Mật khẩu mới và xác nhận mật khẩu không khớp.")
        if body.new_password == body.current_password:
            fail(422, "PASSWORD_UNCHANGED", "Mật khẩu mới phải khác mật khẩu hiện tại.")
        now = clock()
        with connect(path) as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT id, role, username, password_hash FROM users WHERE id=?", (user["id"],)).fetchone()
            if row is None or not verify_password(body.current_password, row["password_hash"]):
                fail(401, "INVALID_CREDENTIALS", "Mật khẩu hiện tại không đúng.")
            new_hash = hash_password(body.new_password)
            db.execute(
                "UPDATE users SET password_hash=?, password_updated_at=?, bearer_disabled=1 WHERE id=?",
                (new_hash, now, user["id"]),
            )
            # Revoke all existing sessions for this user and issue a fresh rotated session
            db.execute("UPDATE sessions SET revoked_at=? WHERE user_id=? AND revoked_at IS NULL", (now, user["id"]))
            raw_token, csrf_token, expires_at = _create_session(db, user["id"], now)
        _set_session_cookie(response, request, raw_token)
        return {
            "ok": True,
            "user": {"id": row["id"], "role": row["role"], "username": row["username"]},
            "csrf_token": csrf_token,
            "expires_at": expires_at,
        }
