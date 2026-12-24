from fastapi import APIRouter, Request

from app.schemas.stats import StatsResponse
from app.services.stats import ForwardStats

router = APIRouter(tags=["service"])


@router.get("/stats", summary="Статистика запросов POST /forward")
def stats(request: Request) -> StatsResponse:
    """Счётчики с запуска процесса. Квантили по последним 1000 запросам, включая ошибки."""
    counters: ForwardStats = request.app.state.forward_stats
    return counters.snapshot()
