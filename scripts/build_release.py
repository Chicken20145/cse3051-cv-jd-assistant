"""Build a clean local release candidate archive (ZIP + SHA256 + manifest + notes), excluding all runtime data/secrets."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import zipfile

_REPO_ROOT = str(Path(__file__).resolve().parents[1])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

ALLOWED_ROOT_FILES = {
    "README.md", "spec.md", "PRODUCT.md", "DESIGN.md", "AGENTS.md",
    "pytest.ini", "requirements.lock", "requirements-ai.lock", ".gitignore", ".gitattributes", "CONSTRAINTS.md",
}
ALLOWED_DIRS = ("app", "ck08", "models", "scripts", "docs", "tests", ".github")
EXCLUDED_PARTS = {"var", ".venv", ".git", ".agent-handoff", "__pycache__", ".pytest_cache", "node_modules"}
EXCLUDED_EXTS = {".sqlite3", ".sqlite", ".db", ".pyc", ".pyo", ".env", ".log"}


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_included(rel: Path) -> bool:
    parts = rel.parts
    if not parts:
        return False
    if any(p in EXCLUDED_PARTS or p.startswith(".env") for p in parts):
        return False
    low_name = rel.name.lower()
    if rel.suffix.lower() in EXCLUDED_EXTS or "credentials" in low_name or "secret" in low_name:
        return False
    if len(parts) == 1:
        return parts[0] in ALLOWED_ROOT_FILES
    return parts[0] in ALLOWED_DIRS


def build_release(repo_root, output_dir, *, version="v1.0.0-rc.1") -> dict:
    root = Path(repo_root).resolve()
    out = Path(output_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    zip_path = out / f"ck08-{version}.zip"
    sha_path = out / f"ck08-{version}.zip.sha256"
    manifest_path = out / "release-manifest.json"
    notes_path = out / "RELEASE_NOTES.md"

    included = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if _is_included(rel):
            included.append((p, rel))

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for abs_p, rel in included:
            arcname = f"ck08-{version}/{rel.as_posix()}"
            zf.write(abs_p, arcname=arcname)

    zip_sha = _sha256(zip_path)
    sha_path.write_text(f"{zip_sha}  {zip_path.name}\n", encoding="utf-8")

    manifest = {
        "version": version,
        "built_at_utc": datetime.now(timezone.utc).isoformat(),
        "zip_file": zip_path.name,
        "zip_sha256": zip_sha,
        "file_count": len(included),
        "excluded_classes": ["var/", ".env*", ".venv/", ".git/", ".agent-handoff/", "*.sqlite3", "*credentials*", "*secret*"],
        "files": [{"path": rel.as_posix(), "sha256": _sha256(abs_p)} for abs_p, rel in included],
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    notes_path.write_text(
        f"# CK08 Release Candidate {version}\n\n"
        f"- Built UTC: `{manifest['built_at_utc']}`\n"
        f"- Archive: `{zip_path.name}` (`SHA-256: {zip_sha}`)\n"
        f"- Included source/docs/test/lockfile entries: `{len(included)}`\n"
        f"- Excluded: all runtime DBs (`var/`, `*.sqlite3`), credentials, `.env`, `.venv`, `.git`, `.agent-handoff`, private CVs/screenshots.\n"
        f"- Status: Local release candidate — independent Codex review pending; not published.\n",
        encoding="utf-8",
    )
    return {
        "version": version,
        "zip_path": str(zip_path),
        "sha256_path": str(sha_path),
        "manifest_path": str(manifest_path),
        "notes_path": str(notes_path),
        "zip_sha256": zip_sha,
        "file_count": len(included),
    }


def main():
    parser = argparse.ArgumentParser(description="Build local CK08 release candidate archive")
    parser.add_argument("--repo", default=".")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--version", default="v1.0.0-rc.1")
    args = parser.parse_args()
    print(json.dumps(build_release(args.repo, args.output_dir, version=args.version), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
