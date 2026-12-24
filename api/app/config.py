from functools import lru_cache
from pathlib import Path

from argon2 import extract_parameters
from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL, make_url

BASE_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_path: Path = BASE_DIR / "artifacts" / "model.cbm"

    database_url: SecretStr | None = None
    db_host: str | None = None
    db_port: int = Field(default=5432, ge=1, le=65535)
    postgres_user: str = "nba"
    postgres_db: str = "nba"
    postgres_password: SecretStr | None = None

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        hide_input_in_errors=True,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def sqlalchemy_url(self) -> URL:
        if self.database_url and self.database_url.get_secret_value():
            return make_url(self.database_url.get_secret_value())
        if self.db_host:
            if not self.postgres_password or not self.postgres_password.get_secret_value():
                raise ValueError("POSTGRES_PASSWORD is required when DB_HOST is set")
            return URL.create(
                "postgresql+psycopg",
                username=self.postgres_user,
                password=self.postgres_password.get_secret_value(),
                host=self.db_host,
                port=self.db_port,
                database=self.postgres_db,
            )
        return URL.create("sqlite", database=str(BASE_DIR / "nba.sqlite3"))

    @field_validator("model_path")
    @classmethod
    def resolve_model_path(cls, path: Path) -> Path:
        return path if path.is_absolute() else BASE_DIR / path


@lru_cache
def get_settings() -> Settings:
    return Settings()


class AuthSettings(BaseSettings):
    """Отдельная конфигурация для закрытых маршрутов."""

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    auth_username: str = Field(default="admin", min_length=1, max_length=128)
    auth_can_delete: bool = True
    auth_password_hash: SecretStr = Field(min_length=1)
    jwt_secret_key: SecretStr = Field(min_length=32)
    jwt_expire_minutes: int = Field(default=30, ge=1, le=1440)

    @field_validator("auth_password_hash")
    @classmethod
    def validate_password_hash(cls, value: SecretStr) -> SecretStr:
        extract_parameters(value.get_secret_value())
        return value

    @field_validator("jwt_secret_key")
    @classmethod
    def validate_secret(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value().strip()) < 32:
            raise ValueError("JWT_SECRET_KEY must contain at least 32 characters")
        return value
