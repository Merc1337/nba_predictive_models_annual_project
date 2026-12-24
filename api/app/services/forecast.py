from sqlalchemy.orm import Session

from app.db.history import save_prediction
from app.schemas.prediction import PredictionRequest, PredictionResponse
from app.services.prediction import PredictionService
from app.services.preprocessing import build_features


def predict_and_save(
    payload: PredictionRequest, service: PredictionService, session: Session
) -> PredictionResponse:
    prediction = service.predict(build_features(payload))
    result = PredictionResponse(
        bref_id=payload.bref_id,
        player=payload.player,
        season_start=payload.season_start,
        crafted_pm_prediction=prediction,
        model_track="B",
    )
    save_prediction(session, result)
    return result
