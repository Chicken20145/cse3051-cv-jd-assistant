"""SQLite Online Backup and verified non-overwriting Restore utility (FR-12 / TC-21 / OD-11)."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

_REPO_ROOT = str(Path(__file__).resolve().parents[1])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from app.db import initialize


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _db_stats(path: Path) -> dict:
    with sqlite3.connect(str(path)) as db:
        integrity = db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        fk_ok = len(db.execute("PRAGMA foreign_key_check").fetchall()) == 0
        tables = [r[0] for r in db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()]
        counts = {t: db.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in tables}
    return {"integrity_ok": integrity, "fk_ok": fk_ok, "table_counts": counts}


def backup_database(source_db, backup_dir) -> dict:
    src = Path(source_db).resolve()
    if not src.is_file():
        raise FileNotFoundError(f"Source database not found: {src}")
    out_dir = Path(backup_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    utc_now = datetime.now(timezone.utc)
    stamp = utc_now.strftime("%Y%m%dT%H%M%SZ")
    backup_path = out_dir / f"{src.stem}-backup-{stamp}.sqlite3"
    idx = 1
    while backup_path.exists():
        backup_path = out_dir / f"{src.stem}-backup-{stamp}-{idx}.sqlite3"
        idx += 1

    with sqlite3.connect(f"file:{src}?mode=ro", uri=True) as src_conn, sqlite3.connect(str(backup_path)) as dst_conn:
        src_conn.backup(dst_conn)

    stats = _db_stats(backup_path)
    meta = {
        "source_path": str(src),
        "backup_path": str(backup_path),
        "backed_up_at_utc": utc_now.isoformat(),
        "backup_sha256": _sha256_file(backup_path),
        **stats,
    }
    meta_path = backup_path.with_suffix(".meta.json")
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    meta["meta_path"] = str(meta_path)
    return meta


def restore_database(backup_file, target_new_path) -> dict:
    bak = Path(backup_file).resolve()
    if not bak.is_file():
        raise FileNotFoundError(f"Backup file not found: {bak}")
    target = Path(target_new_path).resolve()
    if target.exists():
        raise FileExistsError(f"Refusing to overwrite existing target path: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)

    meta_path = bak.with_suffix(".meta.json")
    backup_utc = "unknown"
    expected_sha = None
    if meta_path.is_file():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        backup_utc = meta.get("backed_up_at_utc", "unknown")
        expected_sha = meta.get("backup_sha256")
    actual_sha = _sha256_file(bak)
    if expected_sha and actual_sha != expected_sha:
        raise ValueError("Backup SHA-256 verification failed")

    with sqlite3.connect(f"file:{bak}?mode=ro", uri=True) as src_conn, sqlite3.connect(str(target)) as dst_conn:
        src_conn.backup(dst_conn)

    # Ensure restore_markers table exists without mutating any job_versions/job_publications state
    initialize(target)
    restored_utc = datetime.now(timezone.utc).isoformat()
    with sqlite3.connect(str(target)) as db:
        db.execute(
            "INSERT INTO restore_markers(restored_from, backup_utc, restored_at_utc, verified_sha256) VALUES(?,?,?,?)",
            (str(bak.name), backup_utc, restored_utc, actual_sha),
        )
        db.commit()

    stats = _db_stats(target)
    return {
        "restored_path": str(target),
        "restored_from": str(bak.name),
        "backup_utc": backup_utc,
        "restored_at_utc": restored_utc,
        "verified_sha256": actual_sha,
        **stats,
    }


def main():
    parser = argparse.ArgumentParser(description="CK08 SQLite backup & non-overwriting restore")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_bak = sub.add_parser("backup")
    p_bak.add_argument("--source", required=True)
    p_bak.add_argument("--backup-dir", required=True)
    p_res = sub.add_parser("restore")
    p_res.add_argument("--backup", required=True)
    p_res.add_argument("--target", required=True)
    args = parser.parse_args()
    if args.cmd == "backup":
        print(json.dumps(backup_database(args.source, args.backup_dir), indent=2, ensure_ascii=False))
    else:
        print(json.dumps(restore_database(args.backup, args.target), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
