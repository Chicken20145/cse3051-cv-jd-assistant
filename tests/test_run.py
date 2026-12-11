import json
import sqlite3
import subprocess
import sys


def test_one_command_prepares_demo_without_printing_credentials(tmp_path):
    path, credentials = tmp_path / "demo.sqlite3", tmp_path / "credentials.json"
    args = [sys.executable, "-m", "app.run", "--demo", "--prepare-only", "--database", str(path),
            "--credentials", str(credentials)]
    first = subprocess.run(args, capture_output=True, text=True)
    assert first.returncode == 0, first.stderr
    tokens = json.loads(credentials.read_text(encoding="utf-8"))
    assert len(set(tokens.values())) == 4
    assert all(token not in first.stdout for token in tokens.values())
    second = subprocess.run(args, capture_output=True, text=True)
    assert second.returncode == 0, second.stderr
    assert json.loads(credentials.read_text(encoding="utf-8")) == tokens
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM documents").fetchone()[0] == 4


def test_normal_launch_initializes_without_seeding_and_preserves_existing(tmp_path):
    path, creds = tmp_path / "normal.sqlite3", tmp_path / "unused-creds.json"
    args = [sys.executable, "-m", "app.run", "--prepare-only", "--database", str(path), "--credentials", str(creds)]
    first = subprocess.run(args, capture_output=True, text=True)
    assert first.returncode == 0, first.stderr
    assert not creds.exists()
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM documents").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM job_versions").fetchone()[0] == 0
        db.execute("INSERT INTO users(id,role,token_hash,expires_at) VALUES(1,'student','hash123',9999999999)")
        db.execute("INSERT INTO documents(id,kind,title,text,owner_id,version) VALUES(10,'cv','Real CV','Skills: Python',1,2)")
        db.commit()
    second = subprocess.run(args, capture_output=True, text=True)
    assert second.returncode == 0, second.stderr
    assert "hash123" not in second.stdout
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1
        assert db.execute("SELECT id, title, version FROM documents").fetchall() == [(10, "Real CV", 2)]
        assert db.execute("SELECT COUNT(*) FROM job_versions").fetchone()[0] == 0
