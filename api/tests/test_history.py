from pathlib import Path
from time import time

import jwt
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from app.config import BASE_DIR
from app.dependencies import get_auth_service
from app.main import create_app
from app.services.auth import ALGORITHM, ISSUER


def test_history_survives_restarts_and_delete(
    database: Path,
    forward_request: dict[str, object],
    password: str,
) -> None:
    with TestClient(create_app()) as first:
        assert first.get("/history").json() == []
        forecast = first.post("/forward", json=forward_request)
        assert forecast.status_code == 200
        records = first.get("/history").json()
        assert len(records) == 1
        entry = records[0]
        assert {k: entry[k] for k in forecast.json()} == forecast.json()
        assert entry["created_at"].endswith("Z")

    with TestClient(create_app()) as second:
        assert second.get("/history").json() == records
        assert second.get(f"/history/{entry['id']}").json() == entry
        for header in ({}, {"Authorization": "Bearer invalid"}):
            assert second.delete("/history", headers=header).status_code == 401
            assert second.get("/history").json() == records
        login = second.post("/auth/token", data={"username": "tester", "password": password})
        assert login.status_code == 200
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        result = second.delete("/history", headers=headers)
        assert result.status_code == 200
        assert result.json() == {"deleted": 1, "deleted_by": "tester"}
        assert second.get("/history").json() == []

    with TestClient(create_app()) as third:
        assert third.get("/history").json() == []
        assert third.get(f"/history/{entry['id']}").status_code == 404
        assert third.delete("/history", headers=headers).json()["deleted"] == 0


def test_expired_jwt_cannot_delete(
    client: TestClient,
    forward_request: dict[str, object],
) -> None:
    assert client.post("/forward", json=forward_request).status_code == 200
    before = client.get("/history").json()
    now = int(time())
    expired = jwt.encode(
        {"sub": "tester", "iss": ISSUER, "iat": now - 60, "exp": now - 1},
        get_auth_service().settings.jwt_secret_key.get_secret_value(),
        algorithm=ALGORITHM,
    )
    response = client.delete("/history", headers={"Authorization": f"Bearer {expired}"})
    assert response.status_code == 401
    assert client.get("/history").json() == before


def test_read_only_user_cannot_delete(
    client: TestClient,
    forward_request: dict[str, object],
    auth_headers: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_CAN_DELETE", "false")
    get_auth_service.cache_clear()
    assert client.get("/auth/me", headers=auth_headers).status_code == 200
    assert client.post("/forward", json=forward_request).status_code == 200
    before = client.get("/history").json()
    assert client.delete("/history", headers=auth_headers).status_code == 403
    assert client.get("/history").json() == before


def test_filtered_pagination(
    client: TestClient,
    forward_request: dict[str, object],
) -> None:
    for name in ("other", "target", "other", "target", "target", "other", "target", "other"):
        response = client.post("/forward", json={**forward_request, "bref_id": name})
        assert response.status_code == 200

    all_records = client.get("/history").json()
    expected = [entry["id"] for entry in all_records if entry["bref_id"] == "target"]
    assert len(expected) == 4
    assert sorted(expected, reverse=True) == expected
    pages: list[int] = []
    for offset in (0, 2):
        response = client.get(
            "/history",
            params={
                "bref_id": "target",
                "season_start": 2026,
                "model_track": "B",
                "limit": 2,
                "offset": offset,
            },
        )
        assert response.status_code == 200
        rows = response.json()
        assert len(rows) == 2
        assert all(row["bref_id"] == "target" for row in rows)
        pages.extend(row["id"] for row in rows)
    assert pages == expected
    assert len(set(pages)) == len(pages)
    for query in (
        "model_track=A",
        "season_start=2027",
        "bref_id=unknown",
        "bref_id=target&offset=4",
    ):
        reply = client.get(f"/history?{query}")
        assert reply.status_code == 200
        assert reply.json() == []


@pytest.mark.parametrize("query", ["limit=0", "limit=-1", "offset=-1", "limit=101", "offset=bad"])
def test_invalid_pagination(client: TestClient, query: str) -> None:
    assert client.get(f"/history?{query}").status_code == 422


def test_validation_error_no_record_and_stats(
    client: TestClient,
    forward_request: dict[str, object],
) -> None:
    initial = client.get("/stats").json()
    assert initial["total"] == 0 and initial["p50_ms"] is None
    assert client.post("/forward", json={}).status_code == 422
    assert client.get("/history").json() == []
    assert client.post("/forward", json=forward_request).status_code == 200
    stats = client.get("/stats").json()
    assert stats["total"] == stats["sample_size"] == 2
    assert stats["successful"] == stats["errors"] == 1
    assert 0 < stats["p50_ms"] <= stats["p95_ms"] <= stats["p99_ms"]


def test_alembic_idempotent(database: Path) -> None:
    config = Config(str(BASE_DIR / "alembic.ini"))
    command.upgrade(config, "head")
    command.check(config)
    command.downgrade(config, "base")
    with TestClient(create_app()) as client:
        assert client.get("/health").status_code == 503
    command.upgrade(config, "head")
    with TestClient(create_app()) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/history").json() == []


def test_stats_quantiles_use_recent_requests() -> None:
    from app.services.stats import ForwardStats

    counters = ForwardStats()
    for i in range(1001):
        counters.record(422 if i == 0 else 200, i)
    data = counters.snapshot()
    assert data.total == 1001 and data.successful == 1000 and data.errors == 1
    assert data.sample_size == 1000
    assert data.p50_ms == pytest.approx(500.5)
    assert data.p95_ms == pytest.approx(950.05)
    assert data.p99_ms == pytest.approx(990.01)
