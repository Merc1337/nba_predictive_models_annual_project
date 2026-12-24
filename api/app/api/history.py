from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query

from app.db.history import clear_history, fetch_prediction, fetch_predictions
from app.dependencies import HistoryEditorDependency, SessionDependency
from app.schemas.history import DeleteResult, HistoryEntry

router = APIRouter(
    prefix="/history",
    tags=["История"],
    responses={503: {"description": "База данных или авторизация недоступны"}},
)


@router.get("", summary="Получить страницу истории от новых прогнозов к старым")
def history(
    session: SessionDependency,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=2**63 - 1)] = 0,
    bref_id: Annotated[str | None, Query(min_length=1, max_length=64)] = None,
    season_start: Annotated[int | None, Query(ge=2000, le=9999)] = None,
    model_track: Annotated[str | None, Query(min_length=1, max_length=32)] = None,
) -> list[HistoryEntry]:
    """Фильтры применяются совместно. Затем выполняется сортировка по id и пагинация."""
    rows = fetch_predictions(
        session,
        bref_id=bref_id,
        season_start=season_start,
        model_track=model_track,
        limit=limit,
        offset=offset,
    )
    return [HistoryEntry.model_validate(row) for row in rows]


@router.get(
    "/{record_id}",
    summary="Получить один прогноз",
    responses={404: {"description": "Прогноз не найден"}},
)
def history_entry(
    record_id: Annotated[int, Path(ge=1, le=2**31 - 1)],
    session: SessionDependency,
) -> HistoryEntry:
    row = fetch_prediction(session, record_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Прогноз не найден")
    return HistoryEntry.model_validate(row)


@router.delete(
    "",
    summary="Удалить всю историю прогнозов",
    responses={
        401: {"description": "JWT отсутствует, недействителен или просрочен"},
        403: {"description": "Вошедшему пользователю запрещено удаление"},
    },
)
def delete_history(user: HistoryEditorDependency, session: SessionDependency) -> DeleteResult:
    """Удаляет все записи без учёта фильтров GET. Требует JWT и разрешения AUTH_CAN_DELETE."""
    return DeleteResult(deleted=clear_history(session), deleted_by=user.username)
