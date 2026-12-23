from catboost import __version__ as catboost_version
from fastapi import APIRouter

from app.dependencies import PredictionServiceDependency
from app.schemas.info import InfoResponse

router = APIRouter(tags=["service"])


@router.get("/info", response_model=InfoResponse)
def info(service: PredictionServiceDependency) -> InfoResponse:
    return InfoResponse(
        service="NBA CraftedPM Forecast API",
        description="Предсезонный прогноз CraftedPM игрока НБА по истории прошлых сезонов",
        target="CraftedPM",
        model_type="CatBoostRegressor",
        model_track="С учетом прошлого CraftedPM",
        catboost_version=catboost_version,
        features_count=len(service.feature_names),
        tree_count=service.tree_count,
        docs_url="/docs",
    )
