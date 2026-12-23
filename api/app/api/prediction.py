from fastapi import APIRouter

from app.dependencies import PredictionServiceDependency
from app.schemas.prediction import PredictionRequest, PredictionResponse
from app.services.preprocessing import build_features

router = APIRouter(tags=["prediction"])


@router.post("/forward", response_model=PredictionResponse)
def forward(
    payload: PredictionRequest,
    service: PredictionServiceDependency,
) -> PredictionResponse:
    features = build_features(payload)
    prediction = service.predict(features)
    return PredictionResponse(
        bref_id=payload.bref_id,
        player=payload.player,
        season_start=payload.season_start,
        crafted_pm_prediction=prediction,
        model_track="B",
    )
