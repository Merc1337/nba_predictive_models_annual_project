from pydantic import BaseModel, Field


class StatsResponse(BaseModel):
    total: int = Field(description="Все POST /forward с момента запуска процесса")
    successful: int
    errors: int
    sample_size: int = Field(description="Число последних запросов для расчёта квантилей")
    p50_ms: float | None
    p95_ms: float | None
    p99_ms: float | None
