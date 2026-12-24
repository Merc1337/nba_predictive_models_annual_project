from datetime import datetime

from sqlalchemy import DateTime, Float, Index, String, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class PredictionRecord(Base):
    __tablename__ = "predictions"
    __table_args__ = (
        Index("ix_predictions_bref_id_id", "bref_id", "id"),
        Index("ix_predictions_season_id", "season_start", "id"),
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    bref_id: Mapped[str] = mapped_column(String(64))
    player: Mapped[str] = mapped_column(String(200))
    season_start: Mapped[int]
    crafted_pm_prediction: Mapped[float] = mapped_column(Float)
    model_track: Mapped[str] = mapped_column(String(32))
