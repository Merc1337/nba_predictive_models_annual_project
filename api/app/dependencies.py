from typing import Annotated

from fastapi import Depends, Request

from app.services.prediction import PredictionService


def get_prediction_service(request: Request) -> PredictionService:
    return request.app.state.prediction_service


PredictionServiceDependency = Annotated[PredictionService, Depends(get_prediction_service)]
