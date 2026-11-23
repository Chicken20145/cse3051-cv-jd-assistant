"""Fail closed on >=200 changed text lines or uncounted binary changes."""
import subprocess
import sys


def changed_lines(numstat):
    total = 0
    for line in numstat.splitlines():
        added, deleted, _ = line.split("\t", 2)
        if not added.isdigit() or not deleted.isdigit():
            raise ValueError("Binary diff requires an explicit instructor-approved review policy")
        total += int(added) + int(deleted)
    return total


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python scripts/check_pr_size.py BASE_SHA HEAD_SHA")
    base, head = sys.argv[1:]
    for ref in (base, head):
        if len(ref) != 40 or any(c not in "0123456789abcdef" for c in ref):
            raise SystemExit("Full hexadecimal commit SHAs required")
    result = subprocess.run(["git", "diff", "--numstat", base + "..." + head, "--"],
                            check=True, text=True, capture_output=True)
    try:
        count = changed_lines(result.stdout)
    except ValueError as exc:
        raise SystemExit(str(exc))
    print(f"PR changed lines: {count}; required <200")
    raise SystemExit(0 if count < 200 else 1)
