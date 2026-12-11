"""Deterministic synthetic fixture; random credentials never enter Git."""
import argparse
import json
import os
import random
import secrets
import time
from pathlib import Path

from app.ck08_jobs import seed_jobs
from app.db import connect, initialize
from app.security import digest


def dataset(seed=3051):
    rng = random.Random(seed)
    return [
        (1, 1, "cv", "CV tổng hợp A", "Python SQLite FastAPI. Dự án tổng hợp số " + str(rng.randint(100, 999)), 1),
        (2, 2, "cv", "CV tổng hợp B", "Java SQL. Hồ sơ kiểm thử quyền sở hữu.", 1),
        (3, 3, "jd", "JD Python tổng hợp", "Yêu cầu Python SQLite FastAPI. §1. Thực tập 8 tuần.", 1),
        (4, 3, "jd", "JD Java tổng hợp", "Yêu cầu Java SQL. §1. Thực tập 10 tuần.", 1),
    ]


def seed_demo(database_path, credentials_path, seed=3051):
    initialize(database_path)
    credentials_path = Path(credentials_path)
    if credentials_path.exists():
        tokens = json.loads(credentials_path.read_text(encoding="utf-8"))
        with connect(database_path) as db:
            for token in tokens.values():
                if not db.execute("SELECT 1 FROM users WHERE token_hash=? AND expires_at>?",
                                  (digest(token), time.time())).fetchone():
                    raise RuntimeError("Credentials không khớp DB hoặc hết hạn; dùng thư mục demo mới.")
            seed_jobs(db, time.time())
        return tokens
    tokens = {name: secrets.token_urlsafe(32) for name in ("student_a", "student_b", "reviewer", "admin")}
    with connect(database_path) as db:
        if db.execute("SELECT COUNT(*) FROM users").fetchone()[0]:
            raise RuntimeError("Không ghi đè tài khoản hiện có. Chọn đường dẫn demo mới.")
        for uid, (name, token) in enumerate(tokens.items(), start=1):
            role = "student" if name.startswith("student_") else name
            db.execute("INSERT INTO users(id,role,token_hash,expires_at) VALUES(?,?,?,?)", (uid, role, digest(token), time.time() + 7*86400))
        db.executemany("INSERT INTO documents VALUES(?,?,?,?,?,?)", dataset(seed))
        seed_jobs(db, time.time())
    credentials_path.parent.mkdir(parents=True, exist_ok=True)
    # owner-only on POSIX; Windows inherits the user's workspace ACL, see deployment guide.
    fd = os.open(credentials_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        json.dump(tokens, stream, indent=2)
    return tokens


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", default="var/demo.sqlite3")
    parser.add_argument("--credentials", default="var/demo-credentials.json")
    parser.add_argument("--seed", type=int, default=3051)
    args = parser.parse_args()
    seed_demo(args.database, args.credentials, args.seed)
    print("Đã tạo/kiểm tra dữ liệu tổng hợp. Khóa nằm trong tệp credentials được Git bỏ qua; không chia sẻ tệp này.")
