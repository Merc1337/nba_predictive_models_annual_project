from catboost import __version__ as catboost_version
from fastapi import APIRouter

from app.db.history import check_history
from app.dependencies import PredictionServiceDependency, SessionDependency
from app.schemas.info import HealthResponse, InfoResponse

router = APIRouter(tags=["service"])


@router.get("/info", response_model=InfoResponse)
def info(service: PredictionServiceDependency) -> InfoResponse:
    return InfoResponse(
        service="NBA CraftedPM Forecast API",
        description="Предсезонный прогноз CraftedPM игрока НБА по истории прошлых сезонов",
        target="CraftedPM",
        model_type="CatBoostRegressor",
        model_track="B — A + прошлый CraftedPM",
        catboost_version=catboost_version,
        features_count=len(service.feature_names),
        tree_count=service.tree_count,
        docs_url="/docs",
    )


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Проверить готовность модели и БД",
    responses={503: {"description": "Схема или база недоступна"}},
)
def health(service: PredictionServiceDependency, session: SessionDependency) -> HealthResponse:
    check_history(session)
    return HealthResponse(status="ok", tree_count=service.tree_count)
