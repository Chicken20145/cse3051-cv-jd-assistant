import sqlite3
import time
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
 session_hash TEXT NOT NULL DEFAULT '',
 action TEXT NOT NULL CHECK(action IN ('create_application','apply_catalog_job','create_application_draft')),
 parameter_hash TEXT NOT NULL,
 expires_at REAL NOT NULL,
 used INTEGER NOT NULL DEFAULT 0 CHECK(used IN (0,1)),
 result_json TEXT CHECK(result_json IS NULL OR json_valid(result_json))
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
 state TEXT NOT NULL CHECK(state IN ('pending_screening','held_for_review','pending_approval','needs_info','approved','rejected')),
 data_json TEXT NOT NULL CHECK(json_valid(data_json)),
 screening_json TEXT CHECK(screening_json IS NULL OR json_valid(screening_json)),
 CHECK(state NOT IN ('held_for_review','pending_approval') OR screening_json IS NOT NULL),
 PRIMARY KEY(job_id,version)
);
CREATE TABLE IF NOT EXISTS job_publications(
 job_id TEXT PRIMARY KEY,
 active_version INTEGER CHECK(active_version IS NULL OR active_version>0),
 status TEXT NOT NULL CHECK(status IN ('published','withdrawn')),
 updated_at REAL NOT NULL,
 updated_by INTEGER REFERENCES users(id)
);
CREATE TABLE IF NOT EXISTS job_drafts(
 id INTEGER PRIMARY KEY,
 job_id TEXT NOT NULL CHECK(length(trim(job_id)) BETWEEN 1 AND 80),
 owner_id INTEGER NOT NULL REFERENCES users(id),
 payload_json TEXT NOT NULL CHECK(json_valid(payload_json)),
 created_at REAL NOT NULL,
 updated_at REAL NOT NULL,
 UNIQUE(owner_id, job_id)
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
 superseded INTEGER NOT NULL DEFAULT 0 CHECK(superseded IN (0,1)),
 confirmation_token_hash TEXT
);
CREATE TABLE IF NOT EXISTS application_drafts(
 id INTEGER PRIMARY KEY,
 user_id INTEGER NOT NULL REFERENCES users(id),
 job_id TEXT NOT NULL CHECK(length(trim(job_id)) BETWEEN 1 AND 80),
 job_version INTEGER NOT NULL CHECK(job_version>0),
 cv_id INTEGER NOT NULL REFERENCES documents(id),
 note TEXT NOT NULL DEFAULT '' CHECK(length(note)<=1000),
 status TEXT NOT NULL DEFAULT 'draft' CHECK(status IN ('draft','submitted')),
 created_at REAL NOT NULL,
 updated_at REAL NOT NULL,
 UNIQUE(user_id, job_id)
);
CREATE TABLE IF NOT EXISTS sessions(
 token_hash TEXT PRIMARY KEY,
 user_id INTEGER NOT NULL REFERENCES users(id),
 csrf_token TEXT NOT NULL,
 created_at REAL NOT NULL,
 expires_at REAL NOT NULL,
 revoked_at REAL
);
CREATE TABLE IF NOT EXISTS auth_attempts(
 id INTEGER PRIMARY KEY,
 bucket TEXT NOT NULL,
 attempted_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS survey_rounds(
 id INTEGER PRIMARY KEY,
 code TEXT NOT NULL UNIQUE CHECK(length(trim(code)) BETWEEN 1 AND 64),
 title TEXT NOT NULL CHECK(length(trim(title)) BETWEEN 1 AND 200),
 cohort TEXT NOT NULL CHECK(length(trim(cohort)) BETWEEN 1 AND 80),
 snapshot_date TEXT NOT NULL CHECK(length(trim(snapshot_date)) BETWEEN 1 AND 40),
 deadline_at REAL NOT NULL,
 timezone TEXT NOT NULL DEFAULT 'Asia/Ho_Chi_Minh',
 status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','closed')),
 created_by INTEGER NOT NULL REFERENCES users(id),
 created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS survey_targets(
 round_id INTEGER NOT NULL REFERENCES survey_rounds(id),
 student_id INTEGER NOT NULL REFERENCES users(id),
 PRIMARY KEY(round_id, student_id)
);
CREATE TABLE IF NOT EXISTS survey_responses(
 id INTEGER PRIMARY KEY,
 round_id INTEGER NOT NULL REFERENCES survey_rounds(id),
 student_id INTEGER NOT NULL REFERENCES users(id),
 receipt_seq INTEGER NOT NULL CHECK(receipt_seq>0),
 employment_status TEXT NOT NULL CHECK(employment_status IN ('employed','unemployed','unknown')),
 note TEXT NOT NULL DEFAULT '' CHECK(length(note)<=500),
 received_at REAL NOT NULL,
 UNIQUE(round_id, receipt_seq)
);
CREATE TABLE IF NOT EXISTS restore_markers(
 id INTEGER PRIMARY KEY,
 restored_from TEXT NOT NULL,
 backup_utc TEXT NOT NULL,
 restored_at_utc TEXT NOT NULL,
 verified_sha256 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS schema_migrations(
 version INTEGER PRIMARY KEY,
 name TEXT NOT NULL,
 applied_at REAL NOT NULL
);
"""


def _columns(db, table):
    return {row[1] for row in db.execute(f"PRAGMA table_info({table})").fetchall()}


def _table_sql(db, table):
    row = db.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone()
    return row[0] if row and row[0] else ""


def migrate(db, now=None):
    ts = time.time() if now is None else float(now)
    # 1. Users auth columns
    user_cols = _columns(db, "users")
    if "username" not in user_cols:
        db.execute("ALTER TABLE users ADD COLUMN username TEXT")
    if "password_hash" not in user_cols:
        db.execute("ALTER TABLE users ADD COLUMN password_hash TEXT")
    if "password_updated_at" not in user_cols:
        db.execute("ALTER TABLE users ADD COLUMN password_updated_at REAL")
    if "bearer_disabled" not in user_cols:
        db.execute("ALTER TABLE users ADD COLUMN bearer_disabled INTEGER NOT NULL DEFAULT 0")
    if "trusted_curator" not in user_cols:
        db.execute("ALTER TABLE users ADD COLUMN trusted_curator INTEGER NOT NULL DEFAULT 1")
    db.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username ON users(lower(username)) WHERE username IS NOT NULL")

    # 2. Confirmations table upgrade (session_hash, apply_catalog_job, create_application_draft, result_json)
    conf_cols = _columns(db, "confirmations")
    conf_sql = _table_sql(db, "confirmations")
    if ("session_hash" not in conf_cols
            or "apply_catalog_job" not in conf_sql
            or "create_application_draft" not in conf_sql):
        db.execute("PRAGMA foreign_keys=OFF")
        db.execute("""
            CREATE TABLE confirmations_v2(
             token_hash TEXT PRIMARY KEY,
             user_id INTEGER NOT NULL REFERENCES users(id),
             session_hash TEXT NOT NULL DEFAULT '',
             action TEXT NOT NULL CHECK(action IN ('create_application','apply_catalog_job','create_application_draft')),
             parameter_hash TEXT NOT NULL,
             expires_at REAL NOT NULL,
             used INTEGER NOT NULL DEFAULT 0 CHECK(used IN (0,1)),
             result_json TEXT CHECK(result_json IS NULL OR json_valid(result_json))
            )
        """)
        sess_expr = "session_hash" if "session_hash" in conf_cols else "''"
        res_expr = "result_json" if "result_json" in conf_cols else "NULL"
        db.execute(f"""
            INSERT INTO confirmations_v2(token_hash,user_id,session_hash,action,parameter_hash,expires_at,used,result_json)
            SELECT token_hash,user_id,{sess_expr},action,parameter_hash,expires_at,used,{res_expr} FROM confirmations
        """)
        db.execute("DROP TABLE confirmations")
        db.execute("ALTER TABLE confirmations_v2 RENAME TO confirmations")
        db.execute("PRAGMA foreign_keys=ON")

    # 3. job_versions needs_info state support
    jv_sql = _table_sql(db, "job_versions")
    if "needs_info" not in jv_sql:
        db.execute("PRAGMA foreign_keys=OFF")
        db.execute("""
            CREATE TABLE job_versions_v2(
             job_id TEXT NOT NULL CHECK(length(job_id) BETWEEN 1 AND 80),
             version INTEGER NOT NULL CHECK(version>0),
             owner_id INTEGER NOT NULL REFERENCES users(id),
             expires_at REAL NOT NULL CHECK(expires_at>0),
             state TEXT NOT NULL CHECK(state IN ('pending_screening','held_for_review','pending_approval','needs_info','approved','rejected')),
             data_json TEXT NOT NULL CHECK(json_valid(data_json)),
             screening_json TEXT CHECK(screening_json IS NULL OR json_valid(screening_json)),
             CHECK(state NOT IN ('held_for_review','pending_approval') OR screening_json IS NOT NULL),
             PRIMARY KEY(job_id,version)
            )
        """)
        db.execute("""
            INSERT INTO job_versions_v2(job_id,version,owner_id,expires_at,state,data_json,screening_json)
            SELECT job_id,version,owner_id,expires_at,state,data_json,screening_json FROM job_versions
        """)
        db.execute("DROP TABLE job_versions")
        db.execute("ALTER TABLE job_versions_v2 RENAME TO job_versions")
        db.execute("PRAGMA foreign_keys=ON")

    # 4. job_applications non-destructive deduplication + active unique (user_id, job_id)
    ja_cols = _columns(db, "job_applications")
    if "cv_text_snapshot" not in ja_cols:
        db.execute("ALTER TABLE job_applications ADD COLUMN cv_text_snapshot TEXT NOT NULL DEFAULT ''")
    if "status" not in ja_cols:
        db.execute("ALTER TABLE job_applications ADD COLUMN status TEXT NOT NULL DEFAULT 'submitted'")
    if "superseded" not in ja_cols:
        db.execute("ALTER TABLE job_applications ADD COLUMN superseded INTEGER NOT NULL DEFAULT 0")
    if "confirmation_token_hash" not in ja_cols:
        db.execute("ALTER TABLE job_applications ADD COLUMN confirmation_token_hash TEXT")
    # Mark any older duplicate (user_id, job_id) rows superseded=1 without deleting history/snapshots
    db.execute("""
        UPDATE job_applications SET superseded=1
        WHERE superseded=0 AND id NOT IN (
            SELECT MIN(id) FROM job_applications WHERE superseded=0 GROUP BY user_id, job_id
        )
    """)
    db.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_job_apps_active_unique "
        "ON job_applications(user_id, job_id) WHERE superseded=0"
    )

    # 5. Backfill job_publications for existing approved versions (without overwriting withdrawn markers)
    db.execute("""
        INSERT OR IGNORE INTO job_publications(job_id, active_version, status, updated_at, updated_by)
        SELECT job_id, MAX(version), 'published', ?, NULL
        FROM job_versions
        WHERE state='approved'
        GROUP BY job_id
    """, (ts,))

    # 6. Record migration marker idempotently
    db.execute(
        "INSERT OR IGNORE INTO schema_migrations(version, name, applied_at) VALUES(1, 'v03_auth_ur04_drafts_pubs', ?)",
        (ts,),
    )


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
        migrate(db)
