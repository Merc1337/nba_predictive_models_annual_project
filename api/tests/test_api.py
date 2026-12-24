from copy import deepcopy

import pytest
from fastapi.testclient import TestClient


def test_info_returns_service_description(client: TestClient) -> None:
    response = client.get("/info")

    assert response.status_code == 200
    body = response.json()
    assert body["target"] == "CraftedPM"
    assert body["model_track"] == "B — A + прошлый CraftedPM"
    assert body["catboost_version"] == "1.2.10"
    assert body["features_count"] == 40
    assert body["tree_count"] == 645
    assert body["docs_url"] == "/docs"


def test_forward_returns_notebook_prediction(
    client: TestClient,
    forward_request: dict[str, object],
    expected_prediction: float,
) -> None:
    response = client.post("/forward", json=forward_request)

    assert response.status_code == 200
    body = response.json()
    assert body == {
        "bref_id": "wembavi01",
        "Player": "Victor Wembanyama",
        "season_start": 2026,
        "CraftedPM_prediction": pytest.approx(expected_prediction, abs=1e-9),
        "model_track": "B",
    }


def test_forward_rejects_duplicate_seasons(
    client: TestClient,
    forward_request: dict[str, object],
) -> None:
    payload = deepcopy(forward_request)

    assert isinstance(payload["history"], list)

    payload["history"].append(deepcopy(payload["history"][0]))

    response = client.post("/forward", json=payload)

    assert response.status_code == 422


def test_forward_rejects_non_past_history(
    client: TestClient,
    forward_request: dict[str, object],
) -> None:
    payload = deepcopy(forward_request)

    assert isinstance(payload["history"], list)

    payload["history"][0]["season_start"] = payload["season_start"]

    response = client.post("/forward", json=payload)

    assert response.status_code == 422


def test_forward_rejects_unknown_fields(
    client: TestClient,
    forward_request: dict[str, object],
) -> None:
    payload = deepcopy(forward_request)
    payload["CraftedPM"] = 10.0

    response = client.post("/forward", json=payload)

    assert response.status_code == 422


def test_openapi_contains_pydantic_request_and_response(client: TestClient) -> None:
    response = client.get("/openapi.json")

    assert response.status_code == 200
    schema = response.json()
    assert "/forward" in schema["paths"]
    assert "/info" in schema["paths"]
    assert "PredictionRequest" in schema["components"]["schemas"]
    assert "PredictionResponse" in schema["components"]["schemas"]
    assert "SeasonHistory" in schema["components"]["schemas"]


def test_health_returns_loaded_model_status(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "tree_count": 645}
