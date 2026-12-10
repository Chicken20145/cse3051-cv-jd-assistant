import sqlite3
from contextlib import contextmanager
from pathlib import Path


SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
 id INTEGER PRIMARY KEY,
 role TEXT NOT NULL CHECK(role IN ('student','reviewer','admin')),
 token_hash TEXT NOT NULL UNIQUE,
 expires_at REAL NOT NULL CHECK(expires_at>0)
);
CREATE TABLE IF NOT EXISTS documents(
 id INTEGER PRIMARY KEY,
 owner_id INTEGER NOT NULL REFERENCES users(id),
 kind TEXT NOT NULL CHECK(kind IN ('cv','jd','source')),
 title TEXT NOT NULL CHECK(length(trim(title)) BETWEEN 1 AND 200),
 text TEXT NOT NULL CHECK(length(trim(text)) BETWEEN 1 AND 20000),
 version INTEGER NOT NULL DEFAULT 1 CHECK(version>0)
);
CREATE TABLE IF NOT EXISTS confirmations(
 token_hash TEXT PRIMARY KEY,
 user_id INTEGER NOT NULL REFERENCES users(id),
 action TEXT NOT NULL CHECK(action='create_application'),
 parameter_hash TEXT NOT NULL,
 expires_at REAL NOT NULL,
 used INTEGER NOT NULL DEFAULT 0 CHECK(used IN (0,1))
);
CREATE TABLE IF NOT EXISTS applications(
 id INTEGER PRIMARY KEY,
 user_id INTEGER NOT NULL REFERENCES users(id),
 cv_id INTEGER NOT NULL REFERENCES documents(id),
 jd_id INTEGER NOT NULL REFERENCES documents(id),
 created_at REAL NOT NULL,
 UNIQUE(user_id,cv_id,jd_id)
);
CREATE TABLE IF NOT EXISTS evaluations(
 id INTEGER PRIMARY KEY,
 user_id INTEGER NOT NULL REFERENCES users(id),
 cv_id INTEGER NOT NULL REFERENCES documents(id),
 jd_id INTEGER NOT NULL REFERENCES documents(id),
 cv_version INTEGER NOT NULL CHECK(cv_version>0),
 jd_version INTEGER NOT NULL CHECK(jd_version>0),
 result_json TEXT NOT NULL,
 created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS job_versions(
 job_id TEXT NOT NULL CHECK(length(job_id) BETWEEN 1 AND 80),
 version INTEGER NOT NULL CHECK(version>0),
 owner_id INTEGER NOT NULL REFERENCES users(id),
 expires_at REAL NOT NULL CHECK(expires_at>0),
 state TEXT NOT NULL CHECK(state IN ('pending_screening','held_for_review','pending_approval','approved','rejected')),
 data_json TEXT NOT NULL CHECK(json_valid(data_json)),
 screening_json TEXT CHECK(screening_json IS NULL OR json_valid(screening_json)),
 CHECK(state NOT IN ('held_for_review','pending_approval') OR screening_json IS NOT NULL),
 PRIMARY KEY(job_id,version)
);
CREATE TABLE IF NOT EXISTS recommendation_runs(
 id INTEGER PRIMARY KEY,
 owner_id INTEGER NOT NULL REFERENCES users(id),
 created_at REAL NOT NULL,
 profile_json TEXT NOT NULL CHECK(json_valid(profile_json)),
 catalog_json TEXT NOT NULL CHECK(json_valid(catalog_json)),
 result_json TEXT NOT NULL CHECK(json_valid(result_json))
);
CREATE TABLE IF NOT EXISTS audit_events(
 id INTEGER PRIMARY KEY,
 user_id INTEGER REFERENCES users(id),
 action TEXT NOT NULL,
 status INTEGER NOT NULL CHECK(status BETWEEN 100 AND 599),
 created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS job_applications(
 id INTEGER PRIMARY KEY,
 user_id INTEGER NOT NULL REFERENCES users(id),
 employer_owner_id INTEGER NOT NULL REFERENCES users(id),
 job_id TEXT NOT NULL,
 job_version INTEGER NOT NULL CHECK(job_version>0),
 cv_id INTEGER NOT NULL REFERENCES documents(id),
 cv_version INTEGER NOT NULL CHECK(cv_version>0),
 job_title TEXT NOT NULL,
 employer TEXT NOT NULL,
 cv_title TEXT NOT NULL,
 cv_text_snapshot TEXT NOT NULL DEFAULT '',
 status TEXT NOT NULL DEFAULT 'submitted' CHECK(status IN ('submitted','reviewing','shortlisted','rejected')),
 created_at REAL NOT NULL,
 UNIQUE(user_id,job_id,job_version,cv_id)
);
"""


@contextmanager
def connect(path):
    db = sqlite3.connect(str(path), timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA busy_timeout=10000")
    try:
        yield db
        db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()


def initialize(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with connect(path) as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript(SCHEMA)
