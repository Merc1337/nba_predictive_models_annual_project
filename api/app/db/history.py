from collections.abc import Sequence

from sqlalchemy import CursorResult, delete, select
from sqlalchemy.orm import Session

from app.db.models import PredictionRecord
from app.schemas.prediction import PredictionResponse


def save_prediction(session: Session, result: PredictionResponse) -> None:
    session.add(PredictionRecord(**result.model_dump(by_alias=False)))
    session.commit()


def fetch_predictions(
    session: Session,
    *,
    bref_id: str | None,
    season_start: int | None,
    model_track: str | None,
    limit: int,
    offset: int,
) -> Sequence[PredictionRecord]:
    query = select(PredictionRecord)
    if bref_id is not None:
        query = query.where(PredictionRecord.bref_id == bref_id)
    if season_start is not None:
        query = query.where(PredictionRecord.season_start == season_start)
    if model_track is not None:
        query = query.where(PredictionRecord.model_track == model_track)
    query = query.order_by(PredictionRecord.id.desc()).offset(offset).limit(limit)
    return session.scalars(query).all()


def fetch_prediction(session: Session, record_id: int) -> PredictionRecord | None:
    return session.get(PredictionRecord, record_id)


def clear_history(session: Session) -> int:
    result = session.execute(delete(PredictionRecord))
    if not isinstance(result, CursorResult):
        raise RuntimeError("The database did not return a deletion count")
    session.commit()
    return result.rowcount


def check_history(session: Session) -> None:
    session.execute(select(PredictionRecord.id).limit(1))
