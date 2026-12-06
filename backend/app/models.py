from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import JSON, BigInteger, Boolean, DateTime, Float, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# Виды тары. Вес каждой фасовки владелец вписывает вручную: {"type": "drum", "kg": 220}
PACK_TYPES = ("bag", "can", "box", "drum", "bigbag", "ibc")

# Старый формат ("bag25") переводим в новый, чтобы уже добавленные товары не сломались
LEGACY_PACKAGES: dict[str, tuple[str, float]] = {
    "bag25": ("bag", 25), "can30": ("can", 30), "box50": ("box", 50),
    "drum120": ("drum", 120), "bigbag500": ("bigbag", 500), "ibc1000": ("ibc", 1000),
}


def fmt_kg(kg: float) -> str:
    return f"{float(kg):g}"


def pack_key(type_: str, kg: float, variant: str | None = None) -> str:
    """Идентификатор фасовки в заявке: "drum:220", с вариантом (страна и т.п.): "bag:25:korea"."""
    return f"{type_}:{fmt_kg(kg)}" + (f":{variant}" if variant else "")


def clean_variant(v) -> str | None:
    """Вариант одной и той же фасовки (например, производитель: korea / china)."""
    if not isinstance(v, str):
        return None
    v = v.strip().replace(":", " ")[:30]
    return v or None


def normalize_packages(raw) -> list[dict]:
    out: list[dict] = []
    seen: set[str] = set()
    for p in raw or []:
        if isinstance(p, str) and p in LEGACY_PACKAGES:
            t, kg = LEGACY_PACKAGES[p]
        elif isinstance(p, dict) and p.get("type") in PACK_TYPES and p.get("kg"):
            t, kg = p["type"], p["kg"]
        else:
            continue
        variant = clean_variant(p.get("variant")) if isinstance(p, dict) else None
        key = pack_key(t, kg, variant)
        if key not in seen:
            seen.add(key)
            item = {"type": t, "kg": float(kg)}
            if variant:
                item["variant"] = variant
                if isinstance(p.get("photo"), str) and p["photo"].startswith("/media/"):
                    item["photo"] = p["photo"]  # фото этого варианта в галерее
            out.append(item)
    return out


CATEGORIES = ("reactive", "disperse", "acid", "auxiliary", "printing", "basic", "chem", "lycra")
LANGS = ("uz", "ru", "tr")


class OrderStatus:
    NEW = "new"
    IN_WORK = "in_work"
    CONTACTED = "contacted"
    PRICED = "priced"
    SHIPPED = "shipped"
    CANCELLED = "cancelled"


class Client(Base):
    __tablename__ = "clients"

    id: Mapped[int] = mapped_column(primary_key=True)
    tg_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    username: Mapped[str | None] = mapped_column(String(64))
    company: Mapped[str] = mapped_column(String(200))
    contact_name: Mapped[str] = mapped_column(String(200))
    phone: Mapped[str] = mapped_column(String(40))
    city: Mapped[str] = mapped_column(String(100), default="")
    lang: Mapped[str] = mapped_column(String(2), default="ru")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(20))
    description_uz: Mapped[str] = mapped_column(Text, default="")
    description_ru: Mapped[str] = mapped_column(Text, default="")
    description_tr: Mapped[str] = mapped_column(Text, default="")
    # Цвет оттенка для красителей (#RRGGBB); у химикатов пусто
    swatch: Mapped[str | None] = mapped_column(String(7))
    photo_url: Mapped[str | None] = mapped_column(String(300))  # главное фото (первое из photos)
    # Все фото товара (галерея), до 6 штук
    photos: Mapped[list | None] = mapped_column(JSON, default=list)
    tds_url: Mapped[str | None] = mapped_column(String(300))
    msds_url: Mapped[str | None] = mapped_column(String(300))
    packages: Mapped[list] = mapped_column(JSON, default=list)
    is_new: Mapped[bool] = mapped_column(Boolean, default=False)
    sale_percent: Mapped[int | None] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"), index=True)
    status: Mapped[str] = mapped_column(String(20), default=OrderStatus.NEW)
    # "yandex" — доставка через Яндекс, "own" — клиент пришлёт свою машину
    delivery: Mapped[str] = mapped_column(String(10))
    address: Mapped[str] = mapped_column(String(300), default="")
    vehicle: Mapped[str] = mapped_column(String(200), default="")
    comment: Mapped[str] = mapped_column(Text, default="")
    manager_tg_id: Mapped[int | None] = mapped_column(BigInteger)
    manager_name: Mapped[str | None] = mapped_column(String(100))
    group_message_id: Mapped[int | None] = mapped_column(BigInteger)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    client: Mapped[Client] = relationship(lazy="joined")
    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order", lazy="selectin", order_by="OrderItem.id", cascade="all, delete-orphan"
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True)
    product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id"), index=True)
    # Название копируется, чтобы заявка не менялась при переименовании товара
    product_name: Mapped[str] = mapped_column(String(200))
    # Вид тары ("drum") и вес одной упаковки в кг
    package: Mapped[str] = mapped_column(String(20))
    package_kg: Mapped[float] = mapped_column(Float)
    qty: Mapped[int] = mapped_column(Integer)
    # Цена в USD за кг, вносит менеджер после согласования
    price_usd: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    priced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    order: Mapped[Order] = relationship(back_populates="items")

    @property
    def total_kg(self) -> float:
        return round(float(self.package_kg) * self.qty, 3)


class Banner(Base):
    """Рекламный баннер наверху каталога. Какие показывать и в каком порядке, решает владелец."""

    __tablename__ = "banners"

    id: Mapped[int] = mapped_column(primary_key=True)
    image_url: Mapped[str] = mapped_column(String(300))
    # Версии баннера на языках клиента {"uz": url, "ru": url, "tr": url}; если нет — показываем image_url
    images: Mapped[dict | None] = mapped_column(JSON, default=None)
    # Если задан, нажатие на баннер открывает этот товар
    product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id", ondelete="SET NULL"))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    sort: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Setting(Base):
    """Настройки, которые меняет владелец (например, контакты)."""

    __tablename__ = "settings"

    key: Mapped[str] = mapped_column(String(50), primary_key=True)
    value: Mapped[dict] = mapped_column(JSON)
