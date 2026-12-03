from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from html import escape

from aiogram import F, Router
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    ForceReply,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    WebAppInfo,
)
from sqlalchemy import select

from ..config import settings, webapp_link
from ..db import SessionLocal
from ..models import Client, Order, OrderStatus
from ..services import fmt_usd, get_contacts, last_prices
from ..models import fmt_kg
from ..texts import client_text, pack_label_ru
from .notify import notify_client, refresh_order_message

router = Router()


def guess_lang(code: str | None) -> str:
    code = (code or "").lower()
    return code if code in ("uz", "ru", "tr") else "ru"


@router.message(CommandStart(), F.chat.type == "private")
async def start(message: Message) -> None:
    async with SessionLocal() as session:
        client = await session.scalar(select(Client).where(Client.tg_id == message.from_user.id))
    lang = client.lang if client else guess_lang(message.from_user.language_code)

    markup = None
    if settings.webapp_url:
        markup = InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text=client_text("open", lang), web_app=WebAppInfo(url=webapp_link()))]]
        )
    await message.answer(client_text("start", lang), reply_markup=markup)


@router.message(Command("contacts"))
async def contacts(message: Message) -> None:
    async with SessionLocal() as session:
        client = await session.scalar(select(Client).where(Client.tg_id == message.from_user.id))
        data = await get_contacts(session)
    lang = client.lang if client else guess_lang(message.from_user.language_code)
    lines = [f"<b>{client_text('contacts', lang)}</b>", ""]
    for p in data.phones:
        lines.append(f"{escape(p.label)}: {escape(p.number)}" if p.label else escape(p.number))
    if data.address:
        lines.append(f"📍 {escape(data.address)}")
    socials = [(data.instagram, "Instagram"), (data.telegram, "Telegram"), (data.facebook, "Facebook")]
    links = [f'<a href="{escape(url)}">{name}</a>' for url, name in socials if url]
    if links:
        lines.append("🌐 " + " · ".join(links))
    if len(lines) == 2:
        lines.append(client_text("no_contacts", lang))
    await message.answer("\n".join(lines), disable_web_page_preview=True)


@router.message(Command("id"))
async def show_id(message: Message) -> None:
    """Помогает настроить бота: показывает ID пользователя и чата."""
    await message.answer(
        f"Ваш Telegram ID: <code>{message.from_user.id}</code>\nID этого чата: <code>{message.chat.id}</code>"
    )


# ---------- Кнопки под заявкой в группе менеджеров ----------


class PriceInput(StatesGroup):
    waiting = State()


@router.callback_query(F.data.startswith("o:"))
async def order_action(cb: CallbackQuery, state: FSMContext) -> None:
    if cb.message is None or cb.message.chat.id != settings.managers_chat_id:
        await cb.answer("Недоступно", show_alert=True)
        return
    _, order_id, action = cb.data.split(":")
    manager = cb.from_user.full_name

    async with SessionLocal() as session:
        order = await session.get(Order, int(order_id))
        if order is None:
            await cb.answer("Заявка не найдена", show_alert=True)
            return
        if order.status in (OrderStatus.SHIPPED, OrderStatus.CANCELLED):
            await cb.answer("Заявка уже закрыта")
            return

        if action == "take":
            if order.manager_tg_id and order.manager_tg_id != cb.from_user.id:
                await cb.answer(f"Заявку уже взял {order.manager_name}", show_alert=True)
                return
            order.status = OrderStatus.IN_WORK
            order.manager_tg_id = cb.from_user.id
            order.manager_name = manager
            await session.commit()
            await notify_client(cb.bot, order, "in_work", manager=manager)
            await cb.message.reply(f"Заявку №{order.id} взял <b>{escape(manager)}</b>. Клиенту отправлено уведомление.")
        elif action == "contacted":
            order.status = OrderStatus.CONTACTED
            await session.commit()
        elif action == "shipped":
            order.status = OrderStatus.SHIPPED
            await session.commit()
            await notify_client(cb.bot, order, "shipped")
        elif action == "cancel":
            order.status = OrderStatus.CANCELLED
            await session.commit()
            await notify_client(cb.bot, order, "cancelled")
        elif action == "price":
            await cb.answer()
            await state.set_state(PriceInput.waiting)
            await state.update_data(order_id=order.id, idx=0)
            await ask_price(cb.message, order, 0, await last_prices(session, order))
            return
        else:
            await cb.answer()
            return

        if not order.manager_name and action != "take":
            order.manager_tg_id, order.manager_name = cb.from_user.id, manager
            await session.commit()
        await refresh_order_message(cb.bot, session, order)
    await cb.answer("Готово")


async def ask_price(message: Message, order: Order, idx: int, history: dict) -> None:
    item = order.items[idx]
    prev = history.get(item.product_id or 0)
    hint = f"\nВ прошлый раз: {fmt_usd(prev[0])}/кг ({prev[1]})" if prev else ""
    current = f"\nСейчас: {fmt_usd(item.price_usd)}/кг" if item.price_usd is not None else ""
    await message.answer(
        f"Заявка №{order.id}, позиция {idx + 1}/{len(order.items)}:\n"
        f"<b>{escape(item.product_name)}</b>, {item.qty} × {pack_label_ru(item.package, item.package_kg)} ({fmt_kg(item.total_kg)} кг)"
        f"{current}{hint}\n\n"
        "Цена в <b>$ за кг</b>? Ответьте числом, «-» чтобы пропустить, /stop чтобы закончить.",
        reply_markup=ForceReply(selective=True, input_field_placeholder="например 4.5"),
    )


@router.message(Command("stop"), StateFilter(PriceInput.waiting))
async def stop_prices(message: Message, state: FSMContext) -> None:
    await finish_prices(message, state)


@router.message(StateFilter(PriceInput.waiting), F.text)
async def price_entered(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    text = message.text.strip().replace(",", ".").replace("$", "").strip()

    async with SessionLocal() as session:
        order = await session.get(Order, data["order_id"])
        if order is None:
            await state.clear()
            return
        idx = data["idx"]
        if text != "-":
            try:
                price = Decimal(text)
                if price <= 0 or price > 100000:
                    raise InvalidOperation
            except InvalidOperation:
                await message.reply("Не понял число. Пример: 4.5 (доллары за кг) или «-».")
                return
            order.items[idx].price_usd = price.quantize(Decimal("0.01"))
            order.items[idx].priced_at = datetime.now(timezone.utc)
            await session.commit()

        idx += 1
        if idx < len(order.items):
            await state.update_data(idx=idx)
            await ask_price(message, order, idx, await last_prices(session, order))
            return
    await finish_prices(message, state)


async def finish_prices(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    await state.clear()
    async with SessionLocal() as session:
        order = await session.get(Order, data["order_id"])
        if order is None:
            return
        if all(i.price_usd is not None for i in order.items) and order.status not in (
            OrderStatus.SHIPPED,
            OrderStatus.CANCELLED,
        ):
            order.status = OrderStatus.PRICED
        if not order.manager_name:
            order.manager_tg_id, order.manager_name = message.from_user.id, message.from_user.full_name
        await session.commit()
        await refresh_order_message(message.bot, session, order)
    await message.answer(f"Цены по заявке №{order.id} сохранены ✅")
