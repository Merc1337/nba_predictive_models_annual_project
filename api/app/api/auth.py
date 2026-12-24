from typing import Annotated

from fastapi import APIRouter, Depends, Response
from fastapi.security import OAuth2PasswordRequestForm

from app.dependencies import (
    AuthServiceDependency,
    CurrentUserDependency,
    auth_unavailable,
    unauthorized,
)
from app.schemas.auth import CurrentUser, TokenResponse
from app.services.auth import AuthConfigurationError

router = APIRouter(
    prefix="/auth",
    tags=["Авторизация"],
    responses={503: {"description": "На сервере не настроена авторизация"}},
)


@router.post(
    "/token",
    response_model=TokenResponse,
    summary="Получить JWT по логину и паролю",
    responses={401: {"description": "Неверный логин или пароль"}},
)
def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    service: AuthServiceDependency,
    response: Response,
) -> TokenResponse:
    """Передайте username и password в форме или используйте Authorize в Swagger UI."""
    try:
        token = service.login(form.username, form.password)
    except AuthConfigurationError:
        raise auth_unavailable() from None
    if token is None:
        raise unauthorized("Неверный логин или пароль")
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return token


@router.get(
    "/me",
    response_model=CurrentUser,
    summary="Проверить JWT и получить логин",
    responses={401: {"description": "Токен отсутствует, недействителен или просрочен"}},
)
def me(user: CurrentUserDependency) -> CurrentUser:
    return user
