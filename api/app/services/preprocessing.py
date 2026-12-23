from app.schemas.prediction import PredictionRequest

SOURCE_STATS = (
    "G",
    "GS",
    "MP",
    "adv_BPM",
    "adv_DBPM",
    "adv_TS%",
    "adv_USG%",
    "adv_AST%",
    "adv_TOV%",
    "adv_ORB%",
    "adv_DRB%",
    "adv_STL%",
    "adv_BLK%",
    "p100_3PA",
    "p100_3P%",
    "p100_FT%",
    "adv_3PAr",
    "adv_FTr",
    "shoot_Dist.",
    "shoot_0-3",
    "shoot_% of FG Ast'd_2P",
    "p100_ORtg",
    "p100_DRtg",
    "pbp_On-Off",
    "pbp_OnCourt",
    "pbp_PG%",
    "pbp_SG%",
    "pbp_SF%",
    "pbp_PF%",
    "pbp_C%",
)
LAG1_SOURCES = tuple(source for source in SOURCE_STATS if source != "GS")
CONTEXT_FEATURES = (
    "Age",
    "is_rookie",
    "has_nba_history",
    "played_last_season",
    "n_observed_prior_seasons",
    "seasons_since_last_played",
)
CPM_FEATURES = (
    "CraftedPM_lag1",
    "CraftedPM_lag2",
    "CraftedPM_lag3",
    "has_cpm_history",
)
SUPPORTED_FEATURES = frozenset(
    (
        *CONTEXT_FEATURES,
        *(f"{source}_lag1" for source in LAG1_SOURCES),
        "GS_over_G_lag1",
        *CPM_FEATURES,
    )
)


def build_features(payload: PredictionRequest) -> dict[str, float | None]:
    history = sorted(payload.history, key=lambda item: item.season_start)
    by_season = {
        item.season_start: item.model_dump(by_alias=True)
        for item in history
    }
    previous = by_season.get(payload.season_start - 1)
    has_history = bool(history)

    features: dict[str, float | None] = {
        "Age": payload.age,
        "is_rookie": float(not has_history),
        "has_nba_history": float(has_history),
        "played_last_season": float(previous is not None and previous["G"] is not None),
        "n_observed_prior_seasons": float(len(history)),
        "seasons_since_last_played": (
            float(payload.season_start - history[-1].season_start)
            if has_history
            else None
        ),
    }

    for source in LAG1_SOURCES:
        features[f"{source}_lag1"] = previous[source] if previous is not None else None

    games = previous["G"] if previous is not None else None
    starts = previous["GS"] if previous is not None else None
    features["GS_over_G_lag1"] = (
        min(max(starts / games, 0.0), 1.0)
        if games is not None and games > 0 and starts is not None
        else None
    )

    for lag in (1, 2, 3):
        shifted_index = len(history) - lag
        value = None
        if shifted_index >= 0:
            shifted = history[shifted_index]
            if payload.season_start - shifted.season_start == lag:
                value = shifted.crafted_pm
        features[f"CraftedPM_lag{lag}"] = value

    features["has_cpm_history"] = float(features["CraftedPM_lag1"] is not None)

    if features.keys() != SUPPORTED_FEATURES:
        raise RuntimeError("Generated features do not match the final model schema")
    return features
