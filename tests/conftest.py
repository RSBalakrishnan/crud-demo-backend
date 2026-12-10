import os
import tempfile

# Must be set BEFORE the app is imported: the settings are read once at import time.
_tmp = tempfile.mkdtemp(prefix="crud_demo_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db".replace("\\", "/")
os.environ["SECRET_KEY"] = "test-secret-long-enough-for-hs256-0123456789"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


def _headers(client, email: str, password: str) -> dict:
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="session")
def admin(client):
    return _headers(client, "admin@example.com", "Admin@123")


@pytest.fixture(scope="session")
def user(client):
    return _headers(client, "user@example.com", "User@123")
