import asyncio
import logging
from contextlib import asynccontextmanager, suppress

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand, MenuButtonWebApp, WebAppInfo
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .api import router as api_router
from .bot.handlers import router as bot_router
from .config import settings, webapp_link
from .catalog_import import import_all
from .db import init_db

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("app")


async def run_bot(bot: Bot) -> None:
    dp = Dispatcher()
    dp.include_router(bot_router)
    with suppress(Exception):
        await bot.set_my_commands(
            [BotCommand(command="start", description="Каталог / Katalog"), BotCommand(command="contacts", description="Контакты / Kontaktlar")]
        )
    if settings.webapp_url:
        with suppress(Exception):
            await bot.set_chat_menu_button(
                menu_button=MenuButtonWebApp(text="Каталог", web_app=WebAppInfo(url=webapp_link()))
            )
    await dp.start_polling(bot, handle_signals=False)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    settings.media_dir.mkdir(parents=True, exist_ok=True)
    try:
        if settings.import_catalog:
            await import_all()
    except Exception:
        log.exception("Не удалось загрузить красители")

    task = None
    app.state.bot = None
    if settings.bot_token and not settings.disable_bot:
        bot = Bot(settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
        app.state.bot = bot
        task = asyncio.create_task(run_bot(bot))
    else:
        log.warning("Бот не запущен: нет BOT_TOKEN или DISABLE_BOT=true")

    yield

    if task:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
        await app.state.bot.session.close()


app = FastAPI(title="Yildiz Chemicals Orders", lifespan=lifespan)
app.include_router(api_router)

settings.media_dir.mkdir(parents=True, exist_ok=True)
app.mount("/media", StaticFiles(directory=settings.media_dir), name="media")


@app.get("/health")
async def health():
    return {"ok": True}


NO_STORE = {"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0", "Pragma": "no-cache", "Expires": "0"}


@app.get("/api/build", include_in_schema=False)
async def build_info():
    """Какой бандл сейчас на сервере: мини-апп сверяет со своим и перезагружается, если устарел."""
    import re

    index = settings.static_dir / "index.html"
    m = re.search(r"/assets/(index-[\w-]+\.js)", index.read_text()) if index.is_file() else None
    return JSONResponse({"js": m.group(1) if m else None}, headers=NO_STORE)


# Собранный фронтенд (webapp/dist): отдаём файлы, а все остальные пути ведём на index.html
if settings.static_dir.exists():
    app.mount("/assets", StaticFiles(directory=settings.static_dir / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    async def spa(path: str):
        file = (settings.static_dir / path).resolve()
        if path and file.is_file() and settings.static_dir.resolve() in file.parents:
            return FileResponse(file)
        # index.html не кэшируем, иначе Telegram показывает старую версию после обновления
        return FileResponse(settings.static_dir / "index.html", headers=NO_STORE)
