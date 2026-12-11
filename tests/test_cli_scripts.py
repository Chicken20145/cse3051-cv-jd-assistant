"""Subprocess CLI tests verifying direct script execution with empty PYTHONPATH."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import zipfile

import pytest

from app.db import initialize

REPO_ROOT = Path(__file__).resolve().parents[1]


def _clean_env() -> dict[str, str]:
    return {k: v for k, v in os.environ.items() if k.upper() != "PYTHONPATH"}


def _run_script(script_name: str, args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    script = f"scripts/{script_name}" if cwd == REPO_ROOT else str(REPO_ROOT / "scripts" / script_name)
    return subprocess.run(
        [sys.executable, script, *args],
        cwd=str(cwd),
        env=_clean_env(),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


@pytest.mark.parametrize("use_tmp_cwd", [False, True])
def test_manage_accounts_help_runs_without_pythonpath(tmp_path, use_tmp_cwd):
    cwd = tmp_path if use_tmp_cwd else REPO_ROOT
    res = _run_script("manage_accounts.py", ["--help"], cwd)
    assert res.returncode == 0, res.stderr
    assert "ModuleNotFoundError" not in res.stderr
    assert "create-admin" in res.stdout
    assert "provision-legacy" in res.stdout
    assert "--password" not in res.stdout

    for subcmd in ("create-admin", "provision-legacy"):
        sub_res = _run_script("manage_accounts.py", [subcmd, "--help"], cwd)
        assert sub_res.returncode == 0, sub_res.stderr
        assert "--password" not in sub_res.stdout


@pytest.mark.parametrize("use_tmp_cwd", [False, True])
def test_backup_restore_cli_runs_without_pythonpath(tmp_path, use_tmp_cwd):
    cwd = tmp_path if use_tmp_cwd else REPO_ROOT
    src_db = tmp_path / "source.sqlite3"
    initialize(src_db)
    backup_dir = tmp_path / "backups"
    restored_db = tmp_path / "restored.sqlite3"

    bak_res = _run_script(
        "backup_restore.py",
        ["backup", "--source", str(src_db), "--backup-dir", str(backup_dir)],
        cwd,
    )
    assert bak_res.returncode == 0, bak_res.stderr
    assert "ModuleNotFoundError" not in bak_res.stderr
    bak_info = json.loads(bak_res.stdout)
    assert bak_info["integrity_ok"] is True
    assert bak_info["fk_ok"] is True
    backup_path = Path(bak_info["backup_path"])
    assert backup_path.is_file()
    assert Path(bak_info["meta_path"]).is_file()

    restore_res = _run_script(
        "backup_restore.py",
        ["restore", "--backup", str(backup_path), "--target", str(restored_db)],
        cwd,
    )
    assert restore_res.returncode == 0, restore_res.stderr
    assert "ModuleNotFoundError" not in restore_res.stderr
    restore_info = json.loads(restore_res.stdout)
    assert restore_info["integrity_ok"] is True
    assert restore_info["fk_ok"] is True
    assert restored_db.is_file()

    with sqlite3.connect(restored_db) as db:
        marker = db.execute(
            "SELECT restored_from, backup_utc, restored_at_utc, verified_sha256 FROM restore_markers"
        ).fetchone()
    assert marker is not None
    assert marker[0] == backup_path.name
    assert marker[3] == bak_info["backup_sha256"]


@pytest.mark.parametrize("use_tmp_cwd", [False, True])
def test_build_release_cli_runs_without_pythonpath(tmp_path, use_tmp_cwd):
    cwd = tmp_path if use_tmp_cwd else REPO_ROOT
    repo_arg = str(REPO_ROOT) if use_tmp_cwd else "."
    out_dir = tmp_path / "release"

    res = _run_script(
        "build_release.py",
        ["--repo", repo_arg, "--output-dir", str(out_dir), "--version", "v1.0.0-rc.1"],
        cwd,
    )
    assert res.returncode == 0, res.stderr
    assert "ModuleNotFoundError" not in res.stderr
    info = json.loads(res.stdout)
    zip_path = Path(info["zip_path"])
    assert zip_path.is_file()
    assert Path(info["sha256_path"]).is_file()
    assert Path(info["manifest_path"]).is_file()

    with zipfile.ZipFile(zip_path, "r") as zf:
        names = zf.namelist()
    assert any(n.endswith("app/main.py") for n in names)
    for forbidden in ("var/", ".env", ".venv/", ".git/", ".agent-handoff/", ".sqlite3", "credentials"):
        assert not [n for n in names if forbidden in n.lower()]
