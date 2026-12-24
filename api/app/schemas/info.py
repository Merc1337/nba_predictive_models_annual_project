from typing import Literal

from pydantic import BaseModel


class InfoResponse(BaseModel):
    service: str
    description: str
    target: str
    model_type: str
    model_track: str
    catboost_version: str
    features_count: int
    tree_count: int
    docs_url: str


class HealthResponse(BaseModel):
    status: Literal["ok"]
    tree_count: int
