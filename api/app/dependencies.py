from functools import lru_cache
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.config import AuthSettings
from app.db.session import get_session
from app.schemas.auth import CurrentUser
from app.services.auth import AuthService
from app.services.prediction import PredictionService


def get_prediction_service(request: Request) -> PredictionService:
    service = request.app.state.prediction_service

    if not isinstance(service, PredictionService):
        raise TypeError("Expected PredictionService instance")

    return service


SessionDependency = Annotated[Session, Depends(get_session)]
PredictionServiceDependency = Annotated[PredictionService, Depends(get_prediction_service)]

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token", scheme_name="JWT")


def unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def auth_unavailable() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Авторизация не настроена на сервере",
    )


@lru_cache
def get_auth_service() -> AuthService:
    try:
        return AuthService(AuthSettings())
    except ValidationError:
        raise auth_unavailable() from None


AuthServiceDependency = Annotated[AuthService, Depends(get_auth_service)]


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    service: AuthServiceDependency,
) -> CurrentUser:
    user = service.current_user(token)
    if user is None:
        raise unauthorized("Токен недействителен или просрочен")
    return user


CurrentUserDependency = Annotated[CurrentUser, Depends(get_current_user)]


def require_history_editor(
    user: CurrentUserDependency,
    service: AuthServiceDependency,
) -> CurrentUser:
    if not service.settings.auth_can_delete:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="У пользователя нет права удалять историю",
        )
    return user


HistoryEditorDependency = Annotated[CurrentUser, Depends(require_history_editor)]
