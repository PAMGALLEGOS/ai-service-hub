import os

os.environ["DATABASE_URL"] = "sqlite:///./test_ash.db"
os.environ["LLM_PROVIDER"] = "mock"
os.environ["JWT_SECRET"] = "test-secret-key-at-least-32-bytes-long!!"
os.environ["RATE_LIMIT"] = "1000/minute"

import pathlib  # noqa: E402

import pytest  # noqa: E402

pathlib.Path("test_ash.db").unlink(missing_ok=True)

from fastapi.testclient import TestClient  # noqa: E402

from src.api.main import app  # noqa: E402
from src.security.rate_limit import limiter  # noqa: E402

limiter.enabled = False
PASSWORD = "SoloLocal-Demo1"


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


def _login(client, email):
    r = client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def laura(client):
    client.cookies.clear()
    return _login(client, "laura.empleado@servicehub.demo")


@pytest.fixture
def carlos(client):
    client.cookies.clear()
    return _login(client, "carlos.empleado@servicehub.demo")


@pytest.fixture
def admin(client):
    client.cookies.clear()
    return _login(client, "admin@servicehub.demo")
