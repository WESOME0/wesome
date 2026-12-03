from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Токен бота от @BotFather
    bot_token: str = ""
    # Telegram ID владельца: только он добавляет и редактирует товары
    owner_id: int = 0
    # ID группы менеджеров, куда приходят заявки (обычно отрицательное число)
    managers_chat_id: int = 0
    # Публичный HTTPS-адрес мини-приложения, например https://shop.example.com
    webapp_url: str = ""

    database_url: str = "sqlite+aiosqlite:///./data/app.db"
    media_dir: Path = Path("./data/media")
    # Папка с собранным фронтендом (webapp/dist)
    static_dir: Path = Path("../webapp/dist")

    # Режим разработки: API принимает заголовок "tma dev:<telegram_id>" без подписи Telegram
    dev_mode: bool = False
    # Не запускать бота (для тестов и локальной вёрстки)
    disable_bot: bool = False
    # Один раз при старте добавить в каталог красители RAIZOL (app/catalog_import.py)
    import_catalog: bool = True


settings = Settings()
