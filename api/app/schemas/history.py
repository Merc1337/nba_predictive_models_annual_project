from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.prediction import PredictionResponse


class HistoryEntry(PredictionResponse):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
    id: int
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def utc_timestamp(cls, value: datetime) -> datetime:
        # SQLite возвращает CURRENT_TIMESTAMP без зоны, в UTC.
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


class DeleteResult(BaseModel):
    deleted: int = Field(ge=0, description="Количество удалённых прогнозов")
    deleted_by: str = Field(description="Логин из проверенного JWT")
