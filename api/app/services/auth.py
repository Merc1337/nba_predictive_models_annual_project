from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.config import AuthSettings
from app.schemas.auth import CurrentUser, TokenResponse

ALGORITHM = "HS256"
ISSUER = "nba-craftedpm-api"


class AuthConfigurationError(Exception):
    """Сохранённый хеш нельзя использовать для проверки пароля."""


class AuthService:
    def __init__(self, settings: AuthSettings) -> None:
        self.settings = settings
        self._hasher = PasswordHasher()

    def login(self, username: str, password: str) -> TokenResponse | None:
        # Выполняем проверку хеша и для неизвестного логина.
        try:
            self._hasher.verify(
                self.settings.auth_password_hash.get_secret_value(), password
            )
        except VerifyMismatchError:
            return None
        except (InvalidHashError, VerificationError) as exc:
            raise AuthConfigurationError from exc
        if username != self.settings.auth_username:
            return None

        now = datetime.now(UTC)
        ttl = timedelta(minutes=self.settings.jwt_expire_minutes)
        token = jwt.encode(
            {"sub": username, "iss": ISSUER, "iat": now, "exp": now + ttl},
            self.settings.jwt_secret_key.get_secret_value(),
            algorithm=ALGORITHM,
        )
        return TokenResponse(access_token=token, expires_in=int(ttl.total_seconds()))

    def current_user(self, token: str) -> CurrentUser | None:
        try:
            claims = jwt.decode(
                token,
                self.settings.jwt_secret_key.get_secret_value(),
                algorithms=[ALGORITHM],
                issuer=ISSUER,
                subject=self.settings.auth_username,
                options={"require": ["sub", "iss", "iat", "exp"]},
            )
        except jwt.InvalidTokenError:
            return None
        return CurrentUser(username=claims["sub"])
