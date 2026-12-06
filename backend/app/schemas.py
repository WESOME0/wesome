from typing import Literal

from pydantic import BaseModel, Field, field_validator

from .models import CATEGORIES, LANGS, clean_variant, pack_key

Lang = Literal["uz", "ru", "tr"]


class RegisterIn(BaseModel):
    company: str = Field(min_length=1, max_length=200)
    contact_name: str = Field(min_length=1, max_length=200)
    phone: str = Field(min_length=5, max_length=40)
    city: str = Field(default="", max_length=100)
    lang: Lang = "ru"


class LangIn(BaseModel):
    lang: Lang


class ClientOut(BaseModel):
    company: str
    contact_name: str
    phone: str
    city: str
    lang: str


class MeOut(BaseModel):
    registered: bool
    is_owner: bool
    client: ClientOut | None = None


class PackageIn(BaseModel):
    type: Literal["bag", "can", "box", "drum", "bigbag", "ibc"]
    kg: float = Field(gt=0, le=100000)
    # Вариант той же фасовки (например, производитель: korea / china) и его фото
    variant: str | None = Field(default=None, max_length=30)
    photo: str | None = Field(default=None, max_length=300)


class ProductOut(BaseModel):
    id: int
    name: str
    category: str
    description: dict[str, str]
    swatch: str | None
    photo_url: str | None
    photos: list[str]
    tds_url: str | None
    msds_url: str | None
    packages: list[dict]
    is_new: bool
    sale_percent: int | None
    is_active: bool


class ProductFlags(BaseModel):
    """Быстрые отметки из списка товаров: только то, что передано, меняется."""
    is_new: bool | None = None
    sale_percent: int | None = Field(default=None, ge=0, le=99)  # 0 — убрать скидку


class ProductIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    category: str
    description: dict[str, str] = Field(default_factory=dict)
    swatch: str | None = None
    photo_url: str | None = None
    photos: list[str] = Field(default_factory=list, max_length=6)
    tds_url: str | None = None
    msds_url: str | None = None
    packages: list[PackageIn] = Field(min_length=1)
    is_new: bool = False
    sale_percent: int | None = Field(default=None, ge=1, le=99)
    is_active: bool = True

    @field_validator("category")
    @classmethod
    def _cat(cls, v: str) -> str:
        if v not in CATEGORIES:
            raise ValueError(f"категория должна быть одной из {CATEGORIES}")
        return v

    @field_validator("packages")
    @classmethod
    def _packs(cls, v: list[PackageIn]) -> list[PackageIn]:
        unique: dict[str, PackageIn] = {}
        for p in v:
            unique.setdefault(pack_key(p.type, p.kg, clean_variant(p.variant)), p)
        return list(unique.values())

    @field_validator("swatch")
    @classmethod
    def _swatch(cls, v: str | None) -> str | None:
        if v in (None, ""):
            return None
        if len(v) != 7 or not v.startswith("#"):
            raise ValueError("цвет в формате #RRGGBB")
        int(v[1:], 16)
        return v.upper()

    @field_validator("description")
    @classmethod
    def _desc(cls, v: dict[str, str]) -> dict[str, str]:
        return {k: (v.get(k) or "").strip() for k in LANGS}


class OrderItemIn(BaseModel):
    product_id: int
    # Ключ фасовки: "drum:220"
    package: str
    qty: int = Field(ge=1, le=100000)


class OrderIn(BaseModel):
    items: list[OrderItemIn] = Field(min_length=1, max_length=100)
    delivery: Literal["yandex", "own"]
    address: str = Field(default="", max_length=300)
    vehicle: str = Field(default="", max_length=200)
    comment: str = Field(default="", max_length=2000)


class OrderItemOut(BaseModel):
    product_id: int | None
    product_name: str
    package: str
    package_kg: float
    qty: int
    total_kg: float


class OrderOut(BaseModel):
    id: int
    status: str
    delivery: str
    address: str
    vehicle: str
    comment: str
    created_at: str
    items: list[OrderItemOut]


class BannerIn(BaseModel):
    image_url: str = Field(min_length=1, max_length=300)
    # Версии на языках клиента: {"uz": url, "ru": url, "tr": url}
    images: dict[str, str] = Field(default_factory=dict)
    product_id: int | None = None
    is_active: bool = True

    @field_validator("images")
    @classmethod
    def _images(cls, v: dict[str, str]) -> dict[str, str]:
        return {k: u for k, u in v.items() if k in LANGS and isinstance(u, str) and 0 < len(u) <= 300}


class BannerOut(BaseModel):
    id: int
    image_url: str
    images: dict[str, str] = {}
    product_id: int | None
    is_active: bool
    sort: int


class MoveIn(BaseModel):
    direction: Literal[-1, 1]


class PhoneIO(BaseModel):
    label: str = Field(default="", max_length=60)
    number: str = Field(min_length=5, max_length=30)


def _social(v: str, base: str) -> str:
    """Ссылка или @имя -> полная https-ссылка."""
    v = (v or "").strip()
    if not v:
        return ""
    if v.startswith("http://"):
        v = "https://" + v[7:]
    if not v.startswith("https://"):
        v = base + v.lstrip("@").strip("/")
    return v


class ContactsIO(BaseModel):
    phones: list[PhoneIO] = Field(default_factory=list, max_length=6)
    instagram: str = Field(default="", max_length=200)
    telegram: str = Field(default="", max_length=200)
    facebook: str = Field(default="", max_length=200)
    address: str = Field(default="", max_length=300)
    # Текст «О компании» на трёх языках
    about: dict[str, str] = Field(default_factory=dict)

    @field_validator("instagram")
    @classmethod
    def _insta(cls, v: str) -> str:
        v = _social(v, "https://www.instagram.com/")
        return v + "/" if v and "instagram.com/" in v and not v.endswith("/") else v

    @field_validator("telegram")
    @classmethod
    def _tg(cls, v: str) -> str:
        return _social(v, "https://t.me/")

    @field_validator("facebook")
    @classmethod
    def _fb(cls, v: str) -> str:
        return _social(v, "https://www.facebook.com/")

    @field_validator("about")
    @classmethod
    def _about(cls, v: dict[str, str]) -> dict[str, str]:
        return {k: (v.get(k) or "").strip()[:2000] for k in LANGS}
