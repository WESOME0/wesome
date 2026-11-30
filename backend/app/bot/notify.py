"""Отправка заявок в группу менеджеров и уведомления клиентам."""

import logging

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..models import Order, OrderStatus
from ..services import last_prices, order_text
from ..texts import client_text

log = logging.getLogger(__name__)


def _btn(text: str, order_id: int, action: str) -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text, callback_data=f"o:{order_id}:{action}")


def order_keyboard(order: Order) -> InlineKeyboardMarkup | None:
    s, oid = order.status, order.id
    if s in (OrderStatus.SHIPPED, OrderStatus.CANCELLED):
        return None
    rows: list[list[InlineKeyboardButton]] = []
    if s == OrderStatus.NEW:
        rows.append([_btn("✋ Взять в работу", oid, "take")])
    else:
        row = []
        if s == OrderStatus.IN_WORK:
            row.append(_btn("📞 Связался", oid, "contacted"))
        row.append(_btn("💵 Изменить цены" if s == OrderStatus.PRICED else "💵 Внести цены", oid, "price"))
        rows.append(row)
        rows.append([_btn("🚚 Отгружено", oid, "shipped")])
    rows.append([_btn("❌ Отменить", oid, "cancel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def send_new_order(bot: Bot, session: AsyncSession, order: Order) -> None:
    try:
        await bot.send_message(order.client.tg_id, client_text("received", order.client.lang, id=order.id))
    except TelegramAPIError as e:
        log.warning("cannot notify client %s: %s", order.client.tg_id, e)

    if not settings.managers_chat_id:
        log.warning("MANAGERS_CHAT_ID не задан, заявка %s не отправлена менеджерам", order.id)
        return
    history = await last_prices(session, order)
    msg = await bot.send_message(
        settings.managers_chat_id,
        order_text(order, history),
        reply_markup=order_keyboard(order),
        disable_web_page_preview=True,
    )
    order.group_message_id = msg.message_id
    await session.commit()


async def refresh_order_message(bot: Bot, session: AsyncSession, order: Order) -> None:
    if not (settings.managers_chat_id and order.group_message_id):
        return
    history = await last_prices(session, order)
    try:
        await bot.edit_message_text(
            order_text(order, history),
            chat_id=settings.managers_chat_id,
            message_id=order.group_message_id,
            reply_markup=order_keyboard(order),
            disable_web_page_preview=True,
        )
    except TelegramAPIError as e:
        # "message is not modified" и подобное не критично
        log.info("edit order %s message: %s", order.id, e)


async def notify_client(bot: Bot, order: Order, key: str, **kw) -> None:
    try:
        await bot.send_message(order.client.tg_id, client_text(key, order.client.lang, id=order.id, **kw))
    except TelegramAPIError as e:
        log.warning("cannot notify client %s: %s", order.client.tg_id, e)
