from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import JSON, BigInteger, Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# Фасовки: ключ -> вес в кг. Названия на трёх языках лежат в texts.py и во фронтенде.
PACKAGES: dict[str, int] = {
    "bag25": 25,
    "can30": 30,
    "box50": 50,
    "drum120": 120,
    "bigbag500": 500,
    "ibc1000": 1000,
}

CATEGORIES = ("reactive", "disperse", "acid", "chem")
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
    photo_url: Mapped[str | None] = mapped_column(String(300))
    tds_url: Mapped[str | None] = mapped_column(String(300))
    msds_url: Mapped[str | None] = mapped_column(String(300))
    packages: Mapped[list[str]] = mapped_column(JSON, default=list)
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
    package: Mapped[str] = mapped_column(String(20))
    package_kg: Mapped[int] = mapped_column(Integer)
    qty: Mapped[int] = mapped_column(Integer)
    # Цена в USD за кг, вносит менеджер после согласования
    price_usd: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    priced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    order: Mapped[Order] = relationship(back_populates="items")

    @property
    def total_kg(self) -> int:
        return self.package_kg * self.qty
