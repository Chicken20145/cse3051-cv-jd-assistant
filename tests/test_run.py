import json
import sqlite3
import subprocess
import sys


def test_one_command_prepares_demo_without_printing_credentials(tmp_path):
    path, credentials = tmp_path / "demo.sqlite3", tmp_path / "credentials.json"
    args = [sys.executable, "-m", "app.run", "--prepare-only", "--database", str(path),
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
