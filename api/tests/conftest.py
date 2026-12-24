import json
from collections.abc import Iterator
from pathlib import Path
from secrets import token_hex, token_urlsafe

import pytest
from alembic import command
from alembic.config import Config
from argon2 import PasswordHasher
from fastapi.testclient import TestClient

from app.config import BASE_DIR, get_settings
from app.dependencies import get_auth_service
from app.main import create_app

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "wembanyama_2026.json"
EXPECTED_PREDICTION = 3.670991526444214


@pytest.fixture(scope="session")
def forward_request() -> dict[str, object]:
    payload: object = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    assert isinstance(payload, dict)
    return payload


@pytest.fixture(scope="session")
def expected_prediction() -> float:
    return EXPECTED_PREDICTION


@pytest.fixture(scope="session")
def password() -> str:
    return token_urlsafe(24)


@pytest.fixture(scope="session")
def password_hash(password: str) -> str:
    return PasswordHasher().hash(password)


@pytest.fixture(autouse=True)
def auth_env(monkeypatch: pytest.MonkeyPatch, password_hash: str) -> Iterator[None]:
    # Данные из локального .env не используются для входа в тестах.
    monkeypatch.setenv("AUTH_USERNAME", "tester")
    monkeypatch.setenv("AUTH_PASSWORD_HASH", password_hash)
    monkeypatch.setenv("JWT_SECRET_KEY", token_hex(32))
    monkeypatch.setenv("JWT_EXPIRE_MINUTES", "15")
    monkeypatch.setenv("AUTH_CAN_DELETE", "true")
    get_auth_service.cache_clear()
    yield
    get_auth_service.cache_clear()


@pytest.fixture
def database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    path = tmp_path / "test.sqlite3"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path.as_posix()}")
    monkeypatch.setenv("MODEL_PATH", "artifacts/model.cbm")
    get_settings.cache_clear()
    try:
        command.upgrade(Config(str(BASE_DIR / "alembic.ini")), "head")
        yield path
    finally:
        get_settings.cache_clear()


@pytest.fixture
def client(database: Path) -> Iterator[TestClient]:
    with TestClient(create_app()) as test_client:
        yield test_client


@pytest.fixture
def auth_headers(client: TestClient, password: str) -> dict[str, str]:
    response = client.post("/auth/token", data={"username": "tester", "password": password})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}
