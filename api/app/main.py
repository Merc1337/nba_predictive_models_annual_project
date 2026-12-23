from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.info import router as info_router
from app.api.prediction import router as prediction_router
from app.config import get_settings
from app.services.prediction import PredictionService


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    app.state.prediction_service = PredictionService(settings.model_path)
    yield


app = FastAPI(
    title="NBA CraftedPM Forecast API",
    summary="Прогноз CraftedPM на сезон по истории игрока",
    version="1.0.0",
    lifespan=lifespan,
)
app.include_router(info_router)
app.include_router(prediction_router)
