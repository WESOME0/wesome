import logging
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from .auth import TgUser, current_user, owner_user
from .config import settings
from .db import get_session
from .models import LEGACY_PACKAGES, Banner, Client, Order, OrderItem, Product, normalize_packages
from .schemas import (
    BannerIn,
    BannerOut,
    ContactsIO,
    MoveIn,
    ClientOut,
    LangIn,
    MeOut,
    OrderIn,
    OrderItemOut,
    OrderOut,
    ProductFlags,
    ProductIn,
    ProductOut,
    RegisterIn,
)
from .services import create_order, get_contacts, save_contacts

log = logging.getLogger(__name__)
router = APIRouter(prefix="/api")

ALLOWED_UPLOADS = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "application/pdf": ".pdf",
}
MAX_UPLOAD = 10 * 1024 * 1024


def product_out(p: Product) -> ProductOut:
    return ProductOut(
        id=p.id,
        name=p.name,
        category=p.category,
        description={"uz": p.description_uz, "ru": p.description_ru, "tr": p.description_tr},
        swatch=p.swatch,
        photo_url=p.photo_url,
        photos=p.photos or ([p.photo_url] if p.photo_url else []),
        tds_url=p.tds_url,
        msds_url=p.msds_url,
        packages=normalize_packages(p.packages),
        is_new=p.is_new,
        sale_percent=p.sale_percent,
        is_active=p.is_active,
    )


def client_out(c: Client) -> ClientOut:
    return ClientOut(company=c.company, contact_name=c.contact_name, phone=c.phone, city=c.city, lang=c.lang)


async def get_client(session: AsyncSession, user: TgUser) -> Client | None:
    return await session.scalar(select(Client).where(Client.tg_id == user.id))


# ---------- Клиент ----------


@router.get("/me", response_model=MeOut)
async def me(user: TgUser = Depends(current_user), session: AsyncSession = Depends(get_session)):
    client = await get_client(session, user)
    return MeOut(registered=client is not None, is_owner=user.is_owner, client=client_out(client) if client else None)


@router.post("/register", response_model=MeOut)
async def register(data: RegisterIn, user: TgUser = Depends(current_user), session: AsyncSession = Depends(get_session)):
    client = await get_client(session, user)
    if client is None:
        client = Client(tg_id=user.id)
        session.add(client)
    client.username = user.username
    client.company = data.company.strip()
    client.contact_name = data.contact_name.strip()
    client.phone = data.phone.strip()
    client.city = data.city.strip()
    client.lang = data.lang
    await session.commit()
    return MeOut(registered=True, is_owner=user.is_owner, client=client_out(client))


@router.post("/me/lang")
async def set_lang(data: LangIn, user: TgUser = Depends(current_user), session: AsyncSession = Depends(get_session)):
    client = await get_client(session, user)
    if client:
        client.lang = data.lang
        await session.commit()
    return {"ok": True}


@router.get("/products", response_model=list[ProductOut])
async def products(_: TgUser = Depends(current_user), session: AsyncSession = Depends(get_session)):
    rows = await session.scalars(select(Product).where(Product.is_active).order_by(Product.category, Product.name))
    return [product_out(p) for p in rows]


@router.post("/orders", response_model=OrderOut)
async def new_order(
    data: OrderIn,
    request: Request,
    user: TgUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
):
    client = await get_client(session, user)
    if client is None:
        raise HTTPException(403, "Сначала заполните регистрацию")
    order = await create_order(session, client, data)

    bot = getattr(request.app.state, "bot", None)
    if bot is not None:
        from .bot.notify import send_new_order

        try:
            await send_new_order(bot, session, order)
        except Exception:  # заявка уже сохранена, не роняем ответ клиенту
            log.exception("failed to send order %s to managers", order.id)
    return order_out(order)


@router.get("/orders", response_model=list[OrderOut])
async def my_orders(user: TgUser = Depends(current_user), session: AsyncSession = Depends(get_session)):
    client = await get_client(session, user)
    if client is None:
        return []
    rows = await session.scalars(
        select(Order).where(Order.client_id == client.id).order_by(Order.id.desc()).limit(50)
    )
    return [order_out(o) for o in rows]


def order_out(o: Order) -> OrderOut:
    return OrderOut(
        id=o.id,
        status=o.status,
        delivery=o.delivery,
        address=o.address,
        vehicle=o.vehicle,
        comment=o.comment,
        created_at=o.created_at.isoformat(),
        items=[
            OrderItemOut(
                product_id=i.product_id,
                product_name=i.product_name,
                package=LEGACY_PACKAGES[i.package][0] if i.package in LEGACY_PACKAGES else i.package,
                package_kg=i.package_kg,
                qty=i.qty,
                total_kg=i.total_kg,
            )
            for i in o.items
        ],
    )


# ---------- Владелец: каталог ----------


@router.get("/admin/products", response_model=list[ProductOut])
async def admin_products(_: TgUser = Depends(owner_user), session: AsyncSession = Depends(get_session)):
    rows = await session.scalars(select(Product).order_by(Product.is_active.desc(), Product.name))
    return [product_out(p) for p in rows]


def apply_product(p: Product, data: ProductIn) -> None:
    p.name = data.name.strip()
    p.category = data.category
    p.description_uz = data.description["uz"]
    p.description_ru = data.description["ru"]
    p.description_tr = data.description["tr"]
    p.swatch = data.swatch
    photos = [u for u in dict.fromkeys(data.photos) if u] or ([data.photo_url] if data.photo_url else [])
    p.photos = photos
    p.photo_url = photos[0] if photos else None
    p.tds_url = data.tds_url
    p.msds_url = data.msds_url
    p.packages = normalize_packages([pk.model_dump() for pk in data.packages])
    p.is_new = data.is_new
    p.sale_percent = data.sale_percent
    p.is_active = data.is_active


@router.post("/admin/products", response_model=ProductOut)
async def create_product(data: ProductIn, _: TgUser = Depends(owner_user), session: AsyncSession = Depends(get_session)):
    p = Product()
    apply_product(p, data)
    session.add(p)
    await session.commit()
    return product_out(p)


@router.put("/admin/products/{product_id}", response_model=ProductOut)
async def update_product(
    product_id: int, data: ProductIn, _: TgUser = Depends(owner_user), session: AsyncSession = Depends(get_session)
):
    p = await session.get(Product, product_id)
    if p is None:
        raise HTTPException(404, "Товар не найден")
    apply_product(p, data)
    await session.commit()
    return product_out(p)


@router.patch("/admin/products/{product_id}", response_model=ProductOut)
async def set_product_flags(
    product_id: int, data: ProductFlags, _: TgUser = Depends(owner_user), session: AsyncSession = Depends(get_session)
):
    p = await session.get(Product, product_id)
    if p is None:
        raise HTTPException(404, "Товар не найден")
    if data.is_new is not None:
        p.is_new = data.is_new
    if "sale_percent" in data.model_fields_set:
        p.sale_percent = data.sale_percent or None
    await session.commit()
    return product_out(p)


@router.delete("/admin/products/{product_id}")
async def delete_product(product_id: int, _: TgUser = Depends(owner_user), session: AsyncSession = Depends(get_session)):
    """Удаляет товар насовсем. Старые заявки остаются: в них сохранено название товара."""
    p = await session.get(Product, product_id)
    if p is None:
        raise HTTPException(404, "Товар не найден")
    await session.execute(update(OrderItem).where(OrderItem.product_id == product_id).values(product_id=None))
    await session.execute(update(Banner).where(Banner.product_id == product_id).values(product_id=None))
    await session.delete(p)
    await session.commit()
    return {"ok": True}


@router.post("/admin/upload")
async def upload(file: UploadFile = File(...), _: TgUser = Depends(owner_user)):
    ext = ALLOWED_UPLOADS.get(file.content_type or "")
    if not ext:
        raise HTTPException(415, "Можно загружать JPG, PNG, WEBP или PDF")
    content = await file.read(MAX_UPLOAD + 1)
    if len(content) > MAX_UPLOAD:
        raise HTTPException(413, "Файл больше 10 МБ")
    name = f"{uuid.uuid4().hex}{ext}"
    media: Path = settings.media_dir
    media.mkdir(parents=True, exist_ok=True)
    (media / name).write_bytes(content)
    return {"url": f"/media/{name}"}


# ---------- Баннеры ----------


def banner_out(b: Banner) -> BannerOut:
    return BannerOut(
        id=b.id, image_url=b.image_url, images=b.images or {}, product_id=b.product_id, is_active=b.is_active, sort=b.sort
    )


@router.get("/banners", response_model=list[BannerOut])
async def banners(_: TgUser = Depends(current_user), session: AsyncSession = Depends(get_session)):
    rows = await session.scalars(select(Banner).where(Banner.is_active).order_by(Banner.sort, Banner.id))
    return [banner_out(b) for b in rows]


@router.get("/admin/banners", response_model=list[BannerOut])
async def admin_banners(_: TgUser = Depends(owner_user), session: AsyncSession = Depends(get_session)):
    rows = await session.scalars(select(Banner).order_by(Banner.sort, Banner.id))
    return [banner_out(b) for b in rows]


async def _check_product(session: AsyncSession, product_id: int | None) -> None:
    if product_id is not None and await session.get(Product, product_id) is None:
        raise HTTPException(422, "Товар для баннера не найден")


@router.post("/admin/banners", response_model=BannerOut)
async def create_banner(data: BannerIn, _: TgUser = Depends(owner_user), session: AsyncSession = Depends(get_session)):
    await _check_product(session, data.product_id)
    last = await session.scalar(select(func.max(Banner.sort)))
    b = Banner(
        image_url=data.image_url, images=data.images or None, product_id=data.product_id, is_active=data.is_active,
        sort=(last or 0) + 1,
    )
    session.add(b)
    await session.commit()
    return banner_out(b)


@router.put("/admin/banners/{banner_id}", response_model=BannerOut)
async def update_banner(
    banner_id: int, data: BannerIn, _: TgUser = Depends(owner_user), session: AsyncSession = Depends(get_session)
):
    b = await session.get(Banner, banner_id)
    if b is None:
        raise HTTPException(404, "Баннер не найден")
    await _check_product(session, data.product_id)
    b.image_url, b.product_id, b.is_active = data.image_url, data.product_id, data.is_active
    b.images = data.images or None
    await session.commit()
    return banner_out(b)


@router.delete("/admin/banners/{banner_id}")
async def delete_banner(banner_id: int, _: TgUser = Depends(owner_user), session: AsyncSession = Depends(get_session)):
    b = await session.get(Banner, banner_id)
    if b is not None:
        await session.delete(b)
        await session.commit()
    return {"ok": True}


@router.post("/admin/banners/{banner_id}/move", response_model=list[BannerOut])
async def move_banner(
    banner_id: int, data: MoveIn, _: TgUser = Depends(owner_user), session: AsyncSession = Depends(get_session)
):
    rows = list(await session.scalars(select(Banner).order_by(Banner.sort, Banner.id)))
    idx = next((i for i, b in enumerate(rows) if b.id == banner_id), None)
    if idx is None:
        raise HTTPException(404, "Баннер не найден")
    j = idx + data.direction
    if 0 <= j < len(rows):
        rows[idx], rows[j] = rows[j], rows[idx]
    for i, b in enumerate(rows):
        b.sort = i + 1
    await session.commit()
    return [banner_out(b) for b in rows]


# ---------- Контакты ----------


@router.get("/contacts", response_model=ContactsIO)
async def contacts(_: TgUser = Depends(current_user), session: AsyncSession = Depends(get_session)):
    return await get_contacts(session)


@router.put("/admin/contacts", response_model=ContactsIO)
async def update_contacts(data: ContactsIO, _: TgUser = Depends(owner_user), session: AsyncSession = Depends(get_session)):
    return await save_contacts(session, data)
