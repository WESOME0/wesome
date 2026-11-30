"""Проверка подписи Telegram Mini App (initData).

Документация: https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app
"""

import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from urllib.parse import parse_qsl

from fastapi import Header, HTTPException

from .config import settings

MAX_AGE_SECONDS = 24 * 3600


@dataclass
class TgUser:
    id: int
    first_name: str = ""
    last_name: str = ""
    username: str | None = None
    language_code: str | None = None

    @property
    def is_owner(self) -> bool:
        return bool(settings.owner_id) and self.id == settings.owner_id


class InitDataError(Exception):
    pass


def validate_init_data(init_data: str, bot_token: str, max_age: int = MAX_AGE_SECONDS) -> dict:
    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = pairs.pop("hash", None)
    if not received_hash:
        raise InitDataError("hash missing")

    check_string = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    expected = hmac.new(secret, check_string.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, received_hash):
        raise InitDataError("bad signature")

    auth_date = int(pairs.get("auth_date", "0"))
    if max_age and time.time() - auth_date > max_age:
        raise InitDataError("init data expired")

    if "user" not in pairs:
        raise InitDataError("user missing")
    return json.loads(pairs["user"])


async def current_user(authorization: str = Header(default="")) -> TgUser:
    scheme, _, value = authorization.partition(" ")
    if scheme.lower() != "tma" or not value:
        raise HTTPException(401, "Откройте приложение через Telegram")

    if settings.dev_mode and value.startswith("dev:"):
        return TgUser(id=int(value[4:]), first_name="Dev")

    try:
        user = validate_init_data(value, settings.bot_token)
    except (InitDataError, ValueError) as e:
        raise HTTPException(401, f"Неверные данные Telegram: {e}") from e

    return TgUser(
        id=int(user["id"]),
        first_name=user.get("first_name", ""),
        last_name=user.get("last_name", ""),
        username=user.get("username"),
        language_code=user.get("language_code"),
    )


async def owner_user(authorization: str = Header(default="")) -> TgUser:
    user = await current_user(authorization)
    if not user.is_owner:
        raise HTTPException(403, "Только владелец может менять каталог")
    return user
