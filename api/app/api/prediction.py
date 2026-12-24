from fastapi import APIRouter

from app.dependencies import PredictionServiceDependency, SessionDependency
from app.schemas.prediction import PredictionRequest, PredictionResponse
from app.services.forecast import predict_and_save

router = APIRouter(tags=["prediction"])


@router.post(
    "/forward",
    summary="Рассчитать CraftedPM и сохранить прогноз",
    responses={503: {"description": "База данных недоступна"}},
)
def forward(
    payload: PredictionRequest,
    service: PredictionServiceDependency,
    session: SessionDependency,
) -> PredictionResponse:
    return predict_and_save(payload, service, session)
