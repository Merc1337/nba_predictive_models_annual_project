import pytest

from app.schemas.prediction import PredictionRequest, SeasonHistory
from app.services.preprocessing import SUPPORTED_FEATURES, build_features


def make_request(
    history: list[dict[str, float | None]],
    season_start: int = 2026,
) -> PredictionRequest:
    return PredictionRequest(
        bref_id="test01",
        player="Test Player",
        season_start=season_start,
        age=25,
        history=[SeasonHistory.model_validate(item) for item in history],
    )


def test_rookie_has_no_history_features() -> None:
    features = build_features(make_request(history=[]))

    assert len(features) == 40
    assert set(features) == SUPPORTED_FEATURES
    assert features["Age"] == 25
    assert features["is_rookie"] == 1
    assert features["has_nba_history"] == 0
    assert features["played_last_season"] == 0
    assert features["n_observed_prior_seasons"] == 0
    assert features["seasons_since_last_played"] is None
    assert features["G_lag1"] is None
    assert features["CraftedPM_lag1"] is None
    assert features["has_cpm_history"] == 0


def test_missing_previous_season_does_not_pull_older_cpm() -> None:
    features = build_features(
        make_request(
            history=[
                {"season_start": 2023, "CraftedPM": 1.0},
                {"season_start": 2024, "CraftedPM": 2.0},
            ]
        )
    )

    assert features["CraftedPM_lag1"] is None
    assert features["CraftedPM_lag2"] is None
    assert features["CraftedPM_lag3"] is None
    assert features["has_cpm_history"] == 0
    assert features["n_observed_prior_seasons"] == 2
    assert features["seasons_since_last_played"] == 2


def test_unlabeled_previous_season_keeps_older_calendar_lags() -> None:
    features = build_features(
        make_request(
            history=[
                {"season_start": 2023, "CraftedPM": 1.0},
                {"season_start": 2024, "CraftedPM": 2.0},
                {"season_start": 2025, "CraftedPM": None},
            ]
        )
    )

    assert features["CraftedPM_lag1"] is None
    assert features["CraftedPM_lag2"] == 2.0
    assert features["CraftedPM_lag3"] == 1.0
    assert features["has_cpm_history"] == 0


def test_previous_season_stats_and_start_ratio() -> None:
    features = build_features(
        make_request(
            history=[
                {
                    "season_start": 2025,
                    "G": 64,
                    "GS": 55,
                    "MP": 29.2,
                    "adv_BPM": 10.7,
                    "CraftedPM": 3.0,
                }
            ]
        )
    )

    assert features["G_lag1"] == 64
    assert features["MP_lag1"] == 29.2
    assert features["adv_BPM_lag1"] == 10.7
    assert features["GS_over_G_lag1"] == pytest.approx(55 / 64)
    assert features["played_last_season"] == 1
    assert features["CraftedPM_lag1"] == 3.0
    assert features["has_cpm_history"] == 1


def test_zero_games_produce_missing_start_ratio() -> None:
    features = build_features(
        make_request(history=[{"season_start": 2025, "G": 0, "GS": 0}])
    )

    assert features["played_last_season"] == 1
    assert features["GS_over_G_lag1"] is None
