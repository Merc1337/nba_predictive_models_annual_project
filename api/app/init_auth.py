"""Локальная настройка входа для разработчика. Запуск из api: python -m app.init_auth."""

from getpass import getpass
from pathlib import Path
from secrets import token_hex

from argon2 import PasswordHasher
from dotenv import dotenv_values, set_key

BASE_DIR = Path(__file__).resolve().parents[1]


def configure(path: Path) -> None:
    values = dotenv_values(path)
    if (
        values.get("AUTH_PASSWORD_HASH")
        and values.get("JWT_SECRET_KEY")
        and not values.get("POSTGRES_PASSWORD")
    ):
        set_key(path, "POSTGRES_PASSWORD", token_hex(24))
        print("Добавлен только пароль PostgreSQL. Параметры входа сохранены.")
        return
    if values.get("AUTH_PASSWORD_HASH") or values.get("JWT_SECRET_KEY"):
        raise SystemExit("В .env уже есть настройки доступа. Файл оставлен без изменений.")

    password = getpass("Придумайте пароль (от 12 символов): ")
    if len(password.strip()) < 12:
        raise SystemExit("Слишком короткий пароль. Файл оставлен без изменений.")
    if password != getpass("Повторите пароль: "):
        raise SystemExit("Пароли не совпадают. Файл оставлен без изменений.")

    username = values.get("AUTH_USERNAME") or "admin"
    settings = {
        "AUTH_USERNAME": username,
        "AUTH_PASSWORD_HASH": PasswordHasher().hash(password),
        "JWT_SECRET_KEY": token_hex(32),
        "JWT_EXPIRE_MINUTES": values.get("JWT_EXPIRE_MINUTES") or "30",
        "POSTGRES_PASSWORD": values.get("POSTGRES_PASSWORD") or token_hex(24),
    }
    path.touch(mode=0o600, exist_ok=True)
    for name, value in settings.items():
        set_key(path, name, value, quote_mode="always")
    print(f"Готово. Логин: {username}. Перезапустите API после изменения .env.")


if __name__ == "__main__":
    configure(BASE_DIR / ".env")
