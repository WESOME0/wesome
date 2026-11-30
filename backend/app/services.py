"""Общая логика: создание заявки, история цен, текст заявки для менеджеров."""

from decimal import Decimal
from html import escape

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import PACKAGES, Client, Order, OrderItem, Product
from .schemas import OrderIn
from .texts import PACKAGE_RU, STATUS_RU

DELIVERY_RU = {"yandex": "доставка через Яндекс", "own": "заберёт на своей машине"}
LANG_NAME = {"uz": "узбекский", "ru": "русский", "tr": "турецкий"}


async def create_order(session: AsyncSession, client: Client, data: OrderIn) -> Order:
    ids = {i.product_id for i in data.items}
    products = {
        p.id: p
        for p in (await session.scalars(select(Product).where(Product.id.in_(ids), Product.is_active))).all()
    }

    order = Order(
        client_id=client.id,
        delivery=data.delivery,
        address=data.address.strip() if data.delivery == "yandex" else "",
        vehicle=data.vehicle.strip() if data.delivery == "own" else "",
        comment=data.comment.strip(),
    )
    if data.delivery == "yandex" and not order.address:
        raise HTTPException(422, "Укажите адрес доставки")

    for item in data.items:
        product = products.get(item.product_id)
        if product is None:
            raise HTTPException(422, f"Товар {item.product_id} недоступен")
        if item.package not in product.packages:
            raise HTTPException(422, f"Фасовка {item.package} недоступна для {product.name}")
        order.items.append(
            OrderItem(
                product_id=product.id,
                product_name=product.name,
                package=item.package,
                package_kg=PACKAGES[item.package],
                qty=item.qty,
            )
        )

    session.add(order)
    await session.commit()
    await session.refresh(order, ["client", "items"])
    return order


async def last_prices(session: AsyncSession, order: Order) -> dict[int, tuple[Decimal, str]]:
    """Последняя цена ($/кг) каждого товара для этого клиента в прошлых заявках."""
    product_ids = [i.product_id for i in order.items if i.product_id]
    if not product_ids:
        return {}
    rows = await session.execute(
        select(OrderItem.product_id, OrderItem.price_usd, OrderItem.priced_at)
        .join(Order)
        .where(
            Order.client_id == order.client_id,
            Order.id != order.id,
            OrderItem.product_id.in_(product_ids),
            OrderItem.price_usd.is_not(None),
        )
        .order_by(OrderItem.priced_at.desc(), OrderItem.id.desc())
    )
    result: dict[int, tuple[Decimal, str]] = {}
    for product_id, price, priced_at in rows:
        if product_id not in result:
            result[product_id] = (price, priced_at.strftime("%d.%m.%y") if priced_at else "")
    return result


def fmt_usd(value: Decimal) -> str:
    return f"{value:,.2f}".replace(",", " ") + " $"


def order_text(order: Order, history: dict[int, tuple[Decimal, str]]) -> str:
    c = order.client
    lines = [
        f"<b>Заявка №{order.id}</b> · {STATUS_RU.get(order.status, order.status)}",
        "",
        f"<b>{escape(c.company)}</b>" + (f", {escape(c.city)}" if c.city else ""),
        f"{escape(c.contact_name)} · {escape(c.phone)}",
        f"Язык клиента: {LANG_NAME.get(c.lang, c.lang)}"
        + (f" · <a href=\"tg://user?id={c.tg_id}\">написать</a>" if c.tg_id else ""),
        "",
        "<b>Позиции:</b>",
    ]
    total = Decimal(0)
    has_all_prices = True
    for i in order.items:
        pack = PACKAGE_RU.get(i.package, i.package)
        lines.append(f"• {escape(i.product_name)}: {i.qty} × {pack} ({i.total_kg} кг)")
        if i.price_usd is not None:
            sum_ = i.price_usd * i.total_kg
            total += sum_
            lines.append(f"   цена: {fmt_usd(i.price_usd)}/кг = <b>{fmt_usd(sum_)}</b>")
        else:
            has_all_prices = False
            prev = history.get(i.product_id or 0)
            if prev:
                lines.append(f"   <i>в прошлый раз: {fmt_usd(prev[0])}/кг ({prev[1]})</i>")
            else:
                lines.append("   <i>раньше не брал</i>")
    if has_all_prices and order.items:
        lines += ["", f"<b>Итого: {fmt_usd(total)}</b>"]

    lines += ["", f"Получение: {DELIVERY_RU.get(order.delivery, order.delivery)}"]
    if order.address:
        lines.append(f"Адрес: {escape(order.address)}")
    if order.vehicle:
        lines.append(f"Машина / водитель: {escape(order.vehicle)}")
    if order.comment:
        lines.append(f"Комментарий: «{escape(order.comment)}»")
    if order.manager_name:
        lines += ["", f"Менеджер: <b>{escape(order.manager_name)}</b>"]
    return "\n".join(lines)
