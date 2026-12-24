from typing import Literal

from pydantic import BaseModel, Field


class TokenResponse(BaseModel):
    access_token: str = Field(
        description="JWT для заголовка Authorization: Bearer <токен>"
    )
    token_type: Literal["bearer"] = "bearer"
    expires_in: int = Field(gt=0, description="Срок действия в секундах")


class CurrentUser(BaseModel):
    username: str = Field(description="Логин владельца токена")
