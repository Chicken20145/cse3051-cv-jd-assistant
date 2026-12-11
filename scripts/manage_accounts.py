"""Operator-only interactive CLI for privileged admin creation and legacy account password migration.

Never accepts passwords via CLI flags and never prints secrets.
"""
import argparse
import getpass
import json
from pathlib import Path
import secrets
import sys
import time

_REPO_ROOT = str(Path(__file__).resolve().parents[1])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from app.auth import hash_password, normalize_username, provision_user_password
from app.db import connect, initialize
from app.security import digest


def _prompt_password() -> str:
    pw1 = getpass.getpass("Nhập mật khẩu mới (>= 8 ký tự): ")
    pw2 = getpass.getpass("Xác nhận mật khẩu: ")
    if pw1 != pw2:
        raise SystemExit("Lỗi: Mật khẩu xác nhận không khớp.")
    if len(pw1) < 8 or not pw1.strip():
        raise SystemExit("Lỗi: Mật khẩu phải có ít nhất 8 ký tự và không chỉ chứa khoảng trắng.")
    return pw1


def main():
    parser = argparse.ArgumentParser(description="CK08 operator account provisioning (interactive password only)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_admin = sub.add_parser("create-admin", help="Create a new privileged admin account interactively")
    p_admin.add_argument("--database", required=True)
    p_admin.add_argument("--username", required=True)

    p_legacy = sub.add_parser("provision-legacy", help="Attach username/password to an existing numeric user ID")
    p_legacy.add_argument("--database", required=True)
    p_legacy.add_argument("--user-id", type=int, required=True)
    p_legacy.add_argument("--username", required=True)
    p_legacy.add_argument("--keep-bearer", action="store_true", help="Keep legacy bearer token active (default disables it)")

    args = parser.parse_args()
    initialize(args.database)
    pw = _prompt_password()
    now = time.time()

    if args.command == "create-admin":
        norm = normalize_username(args.username)
        with connect(args.database) as db:
            if db.execute("SELECT 1 FROM users WHERE lower(username)=?", (norm,)).fetchone():
                raise SystemExit(f"Lỗi: Tên đăng nhập '{norm}' đã tồn tại.")
            sentinel = digest("pw-only:" + secrets.token_urlsafe(24))
            cur = db.execute(
                "INSERT INTO users(role, token_hash, expires_at, username, password_hash, password_updated_at, bearer_disabled) "
                "VALUES('admin', ?, ?, ?, ?, ?, 1)",
                (sentinel, now + 365 * 86400, norm, hash_password(pw), now),
            )
            uid = cur.lastrowid
        print(json.dumps({"action": "create-admin", "user_id": uid, "role": "admin", "username": norm}))
    elif args.command == "provision-legacy":
        with connect(args.database) as db:
            res = provision_user_password(
                db, args.user_id, args.username, pw,
                disable_bearer=not args.keep_bearer, now=now,
            )
        print(json.dumps({"action": "provision-legacy", **res}))


if __name__ == "__main__":
    main()
