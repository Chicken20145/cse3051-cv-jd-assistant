23/11/2026 — Test-first evidence
Command: python -m pytest --collect-only -q
Result: 40 acceptance cases collected before app/ existed.
Command: python -m pytest -q --maxfail=1
Result: exit 1; ModuleNotFoundError: No module named 'app' (implementation absent).
These are expected preimplementation failures, not passing test evidence.
