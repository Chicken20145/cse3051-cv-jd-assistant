"""TDD tests for FR-12/TC-21 backup/restore recovery and local release ZIP exclusions."""
from datetime import datetime, timezone
import json
import sqlite3
import zipfile

from conftest import auth


def test_tc21_backup_corrupt_restore_preserves_pending_job_without_auto_publish(env, tmp_path):
    from scripts.backup_restore import backup_database, restore_database
    from app.db import connect

    c, t, path, now = env
    expires = datetime.fromtimestamp(now[0] + 30 * 86400, timezone.utc).isoformat()
    sub = c.post("/api/v1/job-versions/recover-job-01", headers=auth(t, "reviewer"), json={
        "title": "Thực tập Phục hồi", "employer": "Công ty A", "job_type": "internship",
        "description": "Kiểm thử sao lưu và phục hồi.", "requirements": "Biết SQLite.",
        "location": "Hà Nội", "work_mode": "onsite", "expires_at": expires,
        "apply_channel": "internal", "fee": {"status": "no"},
        "salary": {"status": "not_stated"}, "allowance": {"status": "not_stated"},
        "experience": {"status": "not_stated"},
    })
    assert sub.status_code == 201 and sub.json()["state"] == "pending_screening"

    # Move to pending_approval with screening evidence
    with connect(path) as db:
        db.execute(
            "UPDATE job_versions SET state='pending_approval', screening_json=? WHERE job_id='recover-job-01'",
            (json.dumps({"risk_score": 0.1, "threshold": 0.4, "signal_points": {}}),),
        )

    backup_info = backup_database(path, tmp_path / "backups")
    assert backup_info["integrity_ok"] is True and backup_info["fk_ok"] is True

    # Simulate primary corruption on a separate copy (never overwrite original without target)
    corrupt_copy = tmp_path / "corrupt.sqlite3"
    corrupt_copy.write_bytes(b"NOT A VALID SQLITE DATABASE" * 10)

    # Restore to a brand-new verified path
    restored_path = tmp_path / "restored.sqlite3"
    restore_info = restore_database(backup_info["backup_path"], restored_path)
    assert restore_info["integrity_ok"] is True and restore_info["fk_ok"] is True
    assert restore_info["restored_at_utc"]

    with sqlite3.connect(restored_path) as db:
        row = db.execute(
            "SELECT state FROM job_versions WHERE job_id='recover-job-01' AND version=1"
        ).fetchone()
        assert row is not None and row[0] == "pending_approval"
        pub = db.execute("SELECT 1 FROM job_publications WHERE job_id='recover-job-01'").fetchone()
        assert pub is None  # restore NEVER auto-publishes
        marker = db.execute("SELECT restored_from, backup_utc FROM restore_markers").fetchone()
        assert marker is not None


def test_build_release_excludes_secrets_var_venv_git_and_agent_handoff(tmp_path):
    from scripts.build_release import build_release
    from pathlib import Path

    repo_root = Path(__file__).resolve().parents[1]
    out = build_release(repo_root, tmp_path / "release", version="v1.0.0-rc.1")
    zip_path = Path(out["zip_path"])
    assert zip_path.is_file() and Path(out["sha256_path"]).is_file() and Path(out["manifest_path"]).is_file()

    with zipfile.ZipFile(zip_path, "r") as zf:
        names = zf.namelist()
    assert any(n.endswith("app/main.py") for n in names)
    assert any(n.endswith("requirements.lock") for n in names)
    for forbidden in ("var/", ".env", ".venv/", ".git/", ".agent-handoff/", ".sqlite3", "credentials"):
        bad = [n for n in names if forbidden in n.lower()]
        assert not bad, f"Release archive leaked forbidden entries: {bad}"
