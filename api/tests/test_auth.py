from pathlib import Path
from secrets import token_hex
from time import time
from unittest.mock import patch

import jwt
import pytest
from argon2 import PasswordHasher
from dotenv import dotenv_values
from fastapi.testclient import TestClient

from app.dependencies import get_auth_service
from app.init_auth import configure
from app.services.auth import ALGORITHM, ISSUER


def test_login_and_me(client: TestClient, password: str) -> None:
    response = client.post(
        "/auth/token",
        data={"username": "tester", "password": password, "grant_type": "password"},
    )
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 900
    token = body["access_token"]
    assert password not in response.text

    profile = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert profile.status_code == 200
    assert profile.json() == {"username": "tester"}


def test_wrong_credentials_do_not_reveal_login(
    client: TestClient, password: str
) -> None:
    for name, value in [("tester", "incorrect"), ("unknown", password)]:
        response = client.post(
            "/auth/token", data={"username": name, "password": value}
        )
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"
        assert response.json() == {"detail": "Неверный логин или пароль"}


def test_missing_form_field(client: TestClient, password: str) -> None:
    response = client.post("/auth/token", data={"password": password})
    assert response.status_code == 422
    assert password not in response.text


@pytest.mark.parametrize("authorization", ["", "Basic abc", "Bearer invalid"])
def test_missing_or_invalid_token(client: TestClient, authorization: str) -> None:
    headers = {"Authorization": authorization} if authorization else {}
    response = client.get("/auth/me", headers=headers)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "case",
    [
        "expired",
        "missing_exp",
        "wrong_key",
        "wrong_user",
        "wrong_issuer",
        "wrong_algorithm",
    ],
)
def test_reject_invalid_claims_or_signature(client: TestClient, case: str) -> None:
    now = int(time())
    claims: dict[str, str | int] = {
        "sub": "tester",
        "iss": ISSUER,
        "iat": now - 60,
        "exp": now + 600,
    }
    key = get_auth_service().settings.jwt_secret_key.get_secret_value()
    algorithm = ALGORITHM
    if case == "expired":
        claims["exp"] = now - 1
    elif case == "missing_exp":
        del claims["exp"]
    elif case == "wrong_user":
        claims["sub"] = "other"
    elif case == "wrong_issuer":
        claims["iss"] = "another-api"
    elif case == "wrong_key":
        key = token_hex(32)
    elif case == "wrong_algorithm":
        algorithm = "HS512"

    token = jwt.encode(claims, key, algorithm=algorithm)
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("JWT_SECRET_KEY", ""),
        ("JWT_SECRET_KEY", "short"),
        ("JWT_SECRET_KEY", " " * 32),
        ("AUTH_PASSWORD_HASH", "invalid"),
        ("JWT_EXPIRE_MINUTES", "0"),
    ],
)
def test_auth_config_errors(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    name: str,
    value: str,
    password: str,
) -> None:
    monkeypatch.setenv(name, value)
    response = client.post(
        "/auth/token", data={"username": "tester", "password": password}
    )
    assert response.status_code == 503
    assert response.json() == {"detail": "Авторизация не настроена на сервере"}
    assert client.get("/info").status_code == 200


def test_swagger_security(client: TestClient) -> None:
    schema = client.get("/openapi.json").json()
    flow = schema["components"]["securitySchemes"]["JWT"]["flows"]["password"]
    assert flow["tokenUrl"] == "auth/token"
    paths = schema["paths"]
    assert paths["/auth/me"]["get"]["security"] == [{"JWT": []}]
    assert "401" in paths["/auth/me"]["get"]["responses"]
    assert "security" not in paths["/auth/token"]["post"]
    assert "security" not in paths["/info"]["get"]
    assert "security" not in paths["/forward"]["post"]
    assert paths["/history"]["delete"]["security"] == [{"JWT": []}]
    assert {"200", "401", "403"} <= set(paths["/history"]["delete"]["responses"])


def test_configure_preserves_env(tmp_path: Path, password: str) -> None:
    path = tmp_path / ".env"
    path.write_text("MODEL_PATH=custom.cbm\nAUTH_USERNAME=local\n", encoding="utf-8")
    with patch("app.init_auth.getpass", return_value=password):
        configure(path)
    values = dotenv_values(path)
    assert values["MODEL_PATH"] == "custom.cbm"
    assert values["AUTH_USERNAME"] == "local"
    assert len(values.get("JWT_SECRET_KEY") or "") == 64
    assert PasswordHasher().verify(values.get("AUTH_PASSWORD_HASH") or "", password)
    before = path.read_text(encoding="utf-8")
    assert password not in before
    with pytest.raises(SystemExit):
        configure(path)
    assert path.read_text(encoding="utf-8") == before


def test_upgrade_existing_jwt_env(tmp_path: Path, password_hash: str) -> None:
    path = tmp_path / ".env"
    key = token_hex(32)
    path.write_text(
        f"AUTH_PASSWORD_HASH='{password_hash}'\nJWT_SECRET_KEY='{key}'\n",
        encoding="utf-8",
    )
    configure(path)
    config = dotenv_values(path)
    assert config["JWT_SECRET_KEY"] == key
    assert config["AUTH_PASSWORD_HASH"] == password_hash
    assert len(config["POSTGRES_PASSWORD"] or "") == 48
