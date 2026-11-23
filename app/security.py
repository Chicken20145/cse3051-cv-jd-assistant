import hashlib
import json
import secrets

from fastapi import HTTPException

from app.db import connect


def fail(status, code, message):
    raise HTTPException(status_code=status, detail={"code": code, "message": message})


def digest(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def authenticate(path, credential, now):
    if credential is None or credential.scheme.lower() != "bearer":
        fail(401, "UNAUTHENTICATED", "Cần khóa tài khoản demo hợp lệ.")
    with connect(path) as db:
        user = db.execute("SELECT id,role FROM users WHERE token_hash=? AND expires_at>?",
                          (digest(credential.credentials), now)).fetchone()
    if user is None:
        fail(401, "UNAUTHENTICATED", "Khóa không hợp lệ hoặc đã hết hạn.")
    return dict(user)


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
        db.execute("INSERT INTO confirmations VALUES(?,?,?,?,?,0)",
                   (digest(token), user["id"], "create_application",
                    parameter_hash(pair, cv, jd), expires))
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
