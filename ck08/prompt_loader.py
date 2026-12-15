"""Load organized Markdown prompt templates from ck08/prompts/."""

from functools import lru_cache
from pathlib import Path
import re

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"
_VALID_NAME = re.compile(r"^[a-z0-9][a-z0-9_-]*$")


@lru_cache(maxsize=32)
def load_prompt(name: str) -> str:
    """Read and cache a Markdown prompt file by stem name (without .md)."""
    if not isinstance(name, str) or not _VALID_NAME.fullmatch(name):
        raise ValueError(f"Invalid prompt name: {name!r}")
    path = PROMPTS_DIR / f"{name}.md"
    if not path.is_file():
        raise FileNotFoundError(f"Prompt file not found: {path}")
    text = path.read_text(encoding="utf-8-sig").strip()
    if not text:
        raise ValueError(f"Prompt file is empty: {path}")
    return text


def list_prompts() -> dict[str, Path]:
    """Return all available prompt .md files (excluding README.md) sorted by name."""
    if not PROMPTS_DIR.is_dir():
        return {}
    return {
        p.stem: p
        for p in sorted(PROMPTS_DIR.glob("*.md"))
        if p.name.lower() != "readme.md"
    }
