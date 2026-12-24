from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from time import perf_counter

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker
from starlette.middleware.base import RequestResponseEndpoint

from app.api.auth import router as auth_router
from app.api.history import router as history_router
from app.api.info import router as info_router
from app.api.prediction import router as prediction_router
from app.api.stats import router as stats_router
from app.config import get_settings
from app.db.session import build_engine
from app.services.prediction import PredictionService
from app.services.stats import ForwardStats


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    app.state.prediction_service = PredictionService(settings.model_path)
    app.state.forward_stats = ForwardStats()
    engine = build_engine(settings.sqlalchemy_url)
    try:
        app.state.session_factory = sessionmaker(bind=engine, expire_on_commit=False)
        yield
    finally:
        engine.dispose()


async def collect_stats(request: Request, call_next: RequestResponseEndpoint) -> Response:
    if request.method != "POST" or request.url.path != "/forward":
        return await call_next(request)
    start = perf_counter()
    code = 500
    try:
        response = await call_next(request)
        code = response.status_code
        return response
    finally:
        request.app.state.forward_stats.record(code, 1000 * (perf_counter() - start))


async def database_error(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": "База данных недоступна"})


def create_app() -> FastAPI:
    application = FastAPI(
        title="NBA CraftedPM Forecast API",
        summary="Прогноз CraftedPM на сезон по истории игрока",
        version="1.1.0",
        lifespan=lifespan,
    )
    application.middleware("http")(collect_stats)
    application.add_exception_handler(SQLAlchemyError, database_error)
    application.include_router(info_router)
    application.include_router(auth_router)
    application.include_router(prediction_router)
    application.include_router(history_router)
    application.include_router(stats_router)
    return application


app = create_app()
