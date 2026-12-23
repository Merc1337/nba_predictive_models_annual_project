import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "wembanyama_2026.json"
EXPECTED_PREDICTION = 3.670991526444214


@pytest.fixture(scope="session")
def forward_request() -> dict:
    return json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def expected_prediction() -> float:
    return EXPECTED_PREDICTION


@pytest.fixture(scope="session")
def client() -> TestClient:
    with TestClient(app) as test_client:
        yield test_client
