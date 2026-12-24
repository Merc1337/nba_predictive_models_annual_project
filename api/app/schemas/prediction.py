from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ApiModel(BaseModel):
    model_config = ConfigDict(
        populate_by_name=True,
        extra="forbid",
        str_strip_whitespace=True,
    )


class SeasonHistory(ApiModel):
    season_start: int = Field(ge=2000, le=9999, description="Год начала сезона, например 2025 для 2025-26")
    crafted_pm: float | None = Field(default=None, alias="CraftedPM", allow_inf_nan=False)
    g: float | None = Field(default=None, alias="G", ge=0, allow_inf_nan=False, description="Сыгранные матчи")
    gs: float | None = Field(default=None, alias="GS", ge=0, allow_inf_nan=False, description="Матчи в стартовой пятёрке")
    mp: float | None = Field(default=None, alias="MP", ge=0, allow_inf_nan=False, description="Минуты за матч")
    adv_bpm: float | None = Field(default=None, alias="adv_BPM", allow_inf_nan=False)
    adv_dbpm: float | None = Field(default=None, alias="adv_DBPM", allow_inf_nan=False)
    adv_ts_pct: float | None = Field(default=None, alias="adv_TS%", allow_inf_nan=False)
    adv_usg_pct: float | None = Field(default=None, alias="adv_USG%", allow_inf_nan=False)
    adv_ast_pct: float | None = Field(default=None, alias="adv_AST%", allow_inf_nan=False)
    adv_tov_pct: float | None = Field(default=None, alias="adv_TOV%", allow_inf_nan=False)
    adv_orb_pct: float | None = Field(default=None, alias="adv_ORB%", allow_inf_nan=False)
    adv_drb_pct: float | None = Field(default=None, alias="adv_DRB%", allow_inf_nan=False)
    adv_stl_pct: float | None = Field(default=None, alias="adv_STL%", allow_inf_nan=False)
    adv_blk_pct: float | None = Field(default=None, alias="adv_BLK%", allow_inf_nan=False)
    p100_3pa: float | None = Field(default=None, alias="p100_3PA", allow_inf_nan=False)
    p100_3p_pct: float | None = Field(default=None, alias="p100_3P%", allow_inf_nan=False)
    p100_ft_pct: float | None = Field(default=None, alias="p100_FT%", allow_inf_nan=False)
    adv_3par: float | None = Field(default=None, alias="adv_3PAr", allow_inf_nan=False)
    adv_ftr: float | None = Field(default=None, alias="adv_FTr", allow_inf_nan=False)
    shoot_dist: float | None = Field(default=None, alias="shoot_Dist.", allow_inf_nan=False)
    shoot_0_3: float | None = Field(default=None, alias="shoot_0-3", allow_inf_nan=False)
    shoot_assisted_2p_pct: float | None = Field(
        default=None,
        alias="shoot_% of FG Ast'd_2P",
        allow_inf_nan=False,
    )
    p100_ortg: float | None = Field(default=None, alias="p100_ORtg", allow_inf_nan=False)
    p100_drtg: float | None = Field(default=None, alias="p100_DRtg", allow_inf_nan=False)
    pbp_on_off: float | None = Field(default=None, alias="pbp_On-Off", allow_inf_nan=False)
    pbp_on_court: float | None = Field(default=None, alias="pbp_OnCourt", allow_inf_nan=False)
    pbp_pg_pct: float | None = Field(default=None, alias="pbp_PG%", allow_inf_nan=False)
    pbp_sg_pct: float | None = Field(default=None, alias="pbp_SG%", allow_inf_nan=False)
    pbp_sf_pct: float | None = Field(default=None, alias="pbp_SF%", allow_inf_nan=False)
    pbp_pf_pct: float | None = Field(default=None, alias="pbp_PF%", allow_inf_nan=False)
    pbp_c_pct: float | None = Field(default=None, alias="pbp_C%", allow_inf_nan=False)


class PredictionRequest(ApiModel):
    bref_id: str = Field(min_length=1, max_length=64, description="Идентификатор игрока на Basketball Reference")
    player: str = Field(alias="Player", min_length=1, max_length=200)
    season_start: int = Field(ge=2000, le=9999, description="Год начала прогнозируемого сезона")
    age: float = Field(alias="Age", gt=0, le=100, allow_inf_nan=False, description="Возраст на 1 февраля сезона")
    history: list[SeasonHistory] = Field(max_length=100, description="Все доступные прошлые сезоны; [] для новичка")

    @model_validator(mode="after")
    def validate_history(self) -> Self:
        seasons = [item.season_start for item in self.history]
        if len(seasons) != len(set(seasons)):
            raise ValueError("history contains duplicate season_start values")
        if any(season >= self.season_start for season in seasons):
            raise ValueError("history must contain only seasons before season_start")
        return self

    model_config = ConfigDict(
        populate_by_name=True,
        extra="forbid",
        str_strip_whitespace=True,
        json_schema_extra={
            "example": {
                "bref_id": "wembavi01",
                "Player": "Victor Wembanyama",
                "season_start": 2026,
                "Age": 23.0,
                "history": [
                    {
                        "season_start": 2025,
                        "CraftedPM": None,
                        "G": 64.0,
                        "GS": 55.0,
                        "MP": 29.2,
                        "adv_BPM": 10.7,
                    }
                ],
            }
        },
    )


class PredictionResponse(ApiModel):
    bref_id: str
    player: str = Field(alias="Player")
    season_start: int
    crafted_pm_prediction: float = Field(alias="CraftedPM_prediction")
    model_track: str
