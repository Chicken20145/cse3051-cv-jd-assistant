import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def env(tmp_path):
    # Imports delayed so the complete acceptance suite is collectable before implementation.
    from app.main import create_app
    from app.seed import seed_demo

    path = tmp_path / "test.sqlite3"
    tokens = seed_demo(path, tmp_path / "credentials.json")
    now = [1_800_000_000.0]
    app = create_app(path, clock=lambda: now[0])
    with TestClient(app) as client:
        yield client, tokens, path, now


def auth(tokens, role="student_a"):
    return {"Authorization": "Bearer " + tokens[role]}
