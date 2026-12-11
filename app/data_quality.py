"""Reproducible data quality checks for both seed fixtures and real SQLite databases; never prints document contents."""
import argparse
import json
import sqlite3
import time

from app.ck08_jobs import JobInput
from app.seed import dataset


def validate_rows(rows, valid_user_ids):
    errors = []
    seen = set()
    for index, row in enumerate(rows):
        if any(row.get(key) is None or (isinstance(row.get(key), str) and not row[key].strip())
               for key in ("id", "owner_id", "kind", "title", "text", "version")):
            errors.append({"row": index, "code": "missing"})
        identifier = row.get("id")
        if identifier in seen:
            errors.append({"row": index, "code": "duplicate"})
        seen.add(identifier)
        if (row.get("kind") not in ("cv", "jd", "source")
                or not isinstance(row.get("version"), int) or row["version"] < 1
                or len(str(row.get("text", ""))) > 20000
                or len(str(row.get("title", ""))) > 200):
            errors.append({"row": index, "code": "domain"})
        if row.get("owner_id") not in valid_user_ids:
            errors.append({"row": index, "code": "reference"})
    return errors


def validate_database(db_path: str) -> dict:
    now = time.time()
    with sqlite3.connect(f"file:{db_path}?mode=ro", uri=True) as db:
        db.row_factory = sqlite3.Row
        integrity = db.execute("PRAGMA integrity_check").fetchone()[0]
        fk_violations = len(db.execute("PRAGMA foreign_key_check").fetchall())
        user_ids = {r[0] for r in db.execute("SELECT id FROM users").fetchall()}
        doc_rows = [dict(r) for r in db.execute("SELECT id, owner_id, kind, title, text, version FROM documents").fetchall()]
        doc_errors = validate_rows(doc_rows, user_ids)

        job_rows = db.execute("SELECT job_id, version, owner_id, expires_at, state, data_json FROM job_versions").fetchall()
        job_errors = []
        expired_approved = 0
        for row in job_rows:
            if row["owner_id"] not in user_ids:
                job_errors.append({"job_id": row["job_id"], "version": row["version"], "code": "reference"})
            try:
                JobInput.model_validate(json.loads(row["data_json"]))
            except Exception:
                job_errors.append({"job_id": row["job_id"], "version": row["version"], "code": "schema"})
            if row["state"] == "approved" and row["expires_at"] <= now:
                expired_approved += 1
    return {
        "database": str(db_path),
        "integrity_ok": integrity == "ok",
        "fk_violations": fk_violations,
        "users": len(user_ids),
        "documents": len(doc_rows),
        "document_errors": doc_errors,
        "job_versions": len(job_rows),
        "job_errors": job_errors,
        "expired_approved_jobs": expired_approved,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="CK08 data quality validator")
    parser.add_argument("--database", default=None, help="Optional SQLite DB path to validate read-only")
    args = parser.parse_args()
    if args.database:
        report = validate_database(args.database)
        print(json.dumps(report, ensure_ascii=False))
        bad = (not report["integrity_ok"] or report["fk_violations"] > 0
               or bool(report["document_errors"]) or bool(report["job_errors"]))
        raise SystemExit(1 if bad else 0)
    rows = [dict(zip(("id", "owner_id", "kind", "title", "text", "version"), row)) for row in dataset(3051)]
    errors = validate_rows(rows, {1, 2, 3, 4})
    print(json.dumps({"seed": 3051, "records": len(rows), "errors": errors}))
    raise SystemExit(bool(errors))
